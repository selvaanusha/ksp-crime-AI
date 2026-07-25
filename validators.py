"""
Input validation helpers used across routers, particularly to guard
the NL2SQL pipeline against injection and unsafe queries.
"""
import re

_DANGEROUS_KEYWORDS = (
    "drop", "delete", "update", "insert", "alter", "truncate",
    "grant", "revoke", "create", "--", ";--", "xp_cmdshell",
)


def is_safe_readonly_sql(sql: str) -> bool:
    """Returns True only if the SQL is a single, read-only SELECT statement."""
    if not sql:
        return False
    normalized = sql.strip().lower()
    if not normalized.startswith("select"):
        return False
    if ";" in normalized.rstrip(";"):
        # multiple statements - reject
        return False
    for kw in _DANGEROUS_KEYWORDS:
        if re.search(rf"\b{re.escape(kw)}\b", normalized):
            return False
    return True


def sanitize_search_text(text: str) -> str:
    """Strip characters commonly used in injection payloads from free-text search input."""
    return re.sub(r"[;'\"\\]", "", text or "").strip()
