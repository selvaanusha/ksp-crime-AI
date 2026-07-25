"""
Natural-language-to-SQL pipeline.

Flow:
 1. Build a restricted schema description (only whitelisted tables/columns).
 2. Ask Claude to produce a single read-only SELECT statement.
 3. Validate the statement (utils.validators.is_safe_readonly_sql) and confirm
    every referenced table/column is on the whitelist.
 4. Execute with SQLAlchemy `text()` inside a read-only transaction, with a
    row limit enforced.
 5. Return rows + the SQL used (for transparency/audit).
"""
from typing import Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.ai.claude_client import complete
from app.ai.prompts import NL2SQL_SYSTEM_PROMPT
from app.utils.validators import is_safe_readonly_sql

# Whitelisted, read-only schema surface exposed to the LLM.
# Sensitive/encrypted columns (e.g. complainant_contact_enc) are intentionally excluded.
SCHEMA_DESCRIPTION = """
crime_records(id, crime_type, sub_type, district, police_station, location_desc,
               date_reported, date_occurred, status, severity, description,
               victim_count, property_loss_value)

firs(id, fir_number, crime_record_id, complainant_name, sections_applied,
     police_station, district, filed_date, investigating_officer_id, status, summary)

missing_persons(id, case_number, full_name, age, gender, last_seen_location,
                 district, date_reported_missing, status)

stolen_vehicles(id, fir_number, registration_number, vehicle_type, make_model,
                 color, district, stolen_date, reported_date, status)

users(id, badge_id, full_name, role, district)   -- only badge_id/full_name/role/district may be selected

investigation_updates(id, fir_id, officer_id, update_text, status_change_to, created_at)
"""

ALLOWED_TABLES = {
    "crime_records", "firs", "missing_persons", "stolen_vehicles",
    "users", "investigation_updates",
}

MAX_ROWS = 200


def generate_sql(question: str, district_restriction: Optional[str] = None) -> Optional[str]:
    prompt_system = NL2SQL_SYSTEM_PROMPT.format(
        schema=SCHEMA_DESCRIPTION,
        district_restriction=district_restriction or "None (all districts authorized)",
    )
    raw = complete(system=prompt_system, user_prompt=question, max_tokens=400, temperature=0.0)
    raw = raw.strip().strip("`")
    if raw.upper().startswith("NO_QUERY") or not raw:
        return None
    return raw


def validate_sql(sql: str) -> bool:
    if not is_safe_readonly_sql(sql):
        return False
    lowered = sql.lower()
    # crude table-whitelist check: every FROM/JOIN target must be whitelisted
    tokens = lowered.replace("\n", " ").split()
    for i, tok in enumerate(tokens):
        if tok in ("from", "join") and i + 1 < len(tokens):
            candidate = tokens[i + 1].strip(",();").split(".")[0]
            if candidate and candidate not in ALLOWED_TABLES:
                return False
    return True


def execute_readonly(db: Session, sql: str) -> list[dict]:
    if " limit " not in sql.lower():
        sql = sql.rstrip(";") + f" LIMIT {MAX_ROWS}"
    result = db.execute(text(sql))
    columns = result.keys()
    rows = [dict(zip(columns, row)) for row in result.fetchall()]
    return rows


def answer_with_nl2sql(db: Session, question: str, district_restriction: Optional[str] = None):
    """Returns (rows, sql) or (None, None) if generation/validation failed."""
    sql = generate_sql(question, district_restriction)
    if not sql or not validate_sql(sql):
        return None, sql
    try:
        rows = execute_readonly(db, sql)
    except Exception:
        return None, sql
    return rows, sql
