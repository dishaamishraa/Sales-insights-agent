"""Safety layer: only validated, read-only, row-limited SQL ever reaches the database."""
import re, sqlite3

MAX_ROWS = 200
FORBIDDEN = r"\b(insert|update|delete|drop|alter|create|replace|truncate|attach|detach|pragma|vacuum|reindex)\b"

class UnsafeSQL(Exception):
    pass

def validate(sql: str) -> str:
    sql = sql.strip().rstrip(";").strip()
    if not sql:
        raise UnsafeSQL("Empty query.")
    if ";" in sql:
        raise UnsafeSQL("Only one statement is allowed.")
    if not re.match(r"^(select|with)\b", sql, re.IGNORECASE):
        raise UnsafeSQL("Only SELECT queries are allowed.")
    if re.search(FORBIDDEN, sql, re.IGNORECASE):
        raise UnsafeSQL("Query contains a forbidden keyword.")
    return sql

def run_readonly(sql: str, db_path: str = "sales.db"):
    """Returns (columns, rows). Second safety layer: the connection itself is read-only."""
    safe = validate(sql)
    limited = f"SELECT * FROM ({safe}) LIMIT {MAX_ROWS}"
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        cur = conn.execute(limited)
        cols = [d[0] for d in cur.description]
        return cols, [list(r) for r in cur.fetchall()]
    finally:
        conn.close()
