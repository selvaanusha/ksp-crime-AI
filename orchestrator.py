"""
Orchestrates a single chat turn:

 1. Try NL2SQL first for structured/statistical questions ("how many...",
    "who is investigating FIR X", "list theft cases in..."). These get
    grounded, exact answers straight from Postgres.
 2. Fall back to semantic RAG search over FIR/crime text for fuzzy,
    descriptive, or "similar case" style questions.
 3. Compose the final answer with Claude, constrained to ONLY the retrieved
    context, and tagged as database_fact vs ai_summary.
 4. Enforce authorization: results are filtered to the user's district
    unless they are ADMIN/SUPERVISOR (state-wide access).
"""
import json
from typing import Optional

from sqlalchemy.orm import Session

from app.ai import nl2sql
from app.ai.claude_client import complete
from app.ai.conversation_memory import (
    get_or_create_session, append_message, get_recent_history, history_as_text,
)
from app.ai.prompts import RAG_ANSWER_SYSTEM_PROMPT
from app.ai.rag_engine import get_rag_engine
from app.models.user import User, UserRole
from app.utils.audit import log_action

STATE_WIDE_ROLES = {UserRole.ADMIN, UserRole.SUPERVISOR, UserRole.ANALYST}

LANG_NAMES = {"en": "English", "kn": "Kannada (ಕನ್ನಡ)", "hi": "Hindi (हिन्दी)"}


def _district_restriction(user: User) -> Optional[str]:
    if user.role in STATE_WIDE_ROLES:
        return None
    return user.district


def handle_chat_turn(db: Session, user: User, session_id, message: str, language: str = "en"):
    session = get_or_create_session(db, user.id, session_id, language)
    append_message(db, session.id, "user", message)

    history = get_recent_history(db, session.id)
    district_restriction = _district_restriction(user)

    # --- Step 1: structured NL2SQL attempt ---
    rows, sql_used = nl2sql.answer_with_nl2sql(db, message, district_restriction)

    sources = []
    context_parts = []
    answer_type = "ai_summary"

    if rows:
        answer_type = "database_fact"
        context_parts.append("STRUCTURED QUERY RESULTS (JSON):\n" + json.dumps(rows[:50], default=str))
        sources.append({
            "type": "sql_query",
            "reference": sql_used,
            "snippet": f"{len(rows)} row(s) returned",
        })
    else:
        # --- Step 2: semantic RAG fallback ---
        engine = get_rag_engine()
        hits = engine.search(message, top_k=5, district_filter=district_restriction)
        if hits:
            for h in hits:
                context_parts.append(f"[{h['doc_type'].upper()} {h['reference']}] {h['text']}")
                sources.append({
                    "type": h["doc_type"],
                    "reference": h["reference"],
                    "snippet": h["text"][:200],
                })

    if not context_parts:
        answer = (
            "I couldn't find any matching records in the KSP database for this query, "
            "within your authorized access scope. Please refine your question (e.g. district, "
            "date range, FIR number) or verify you have access to this data."
        )
        answer_type = "refusal"
        append_message(db, session.id, "assistant", answer)
        log_action(db, user.id, "AI_QUERY_NO_RESULT", "chatbot", message)
        return session.id, answer, answer_type, sources, sql_used

    context_text = "\n\n".join(context_parts)
    if history:
        context_text = f"CONVERSATION HISTORY:\n{history_as_text(history)}\n\n{context_text}"

    system_prompt = RAG_ANSWER_SYSTEM_PROMPT.format(
        context=context_text, language=LANG_NAMES.get(language, "English")
    )

    try:
        answer = complete(system=system_prompt, user_prompt=message, max_tokens=700, temperature=0.2)
    except RuntimeError as exc:
        answer = f"[AI generation unavailable: {exc}] Raw retrieved context:\n{context_text[:1500]}"

    append_message(db, session.id, "assistant", answer, retrieved_context=json.dumps(sources, default=str))
    log_action(db, user.id, "AI_QUERY", "chatbot", message)

    return session.id, answer, answer_type, sources, sql_used


def summarize_fir(fir_text: str, language: str = "en") -> str:
    from app.ai.prompts import FIR_SUMMARY_SYSTEM_PROMPT
    system_prompt = FIR_SUMMARY_SYSTEM_PROMPT.format(language=LANG_NAMES.get(language, "English"))
    return complete(system=system_prompt, user_prompt=fir_text, max_tokens=350, temperature=0.2)


def find_similar_cases(reference_text: str, exclude_doc_id: Optional[str] = None):
    engine = get_rag_engine()
    return engine.similar_cases(reference_text, exclude_doc_id=exclude_doc_id, top_k=5)
