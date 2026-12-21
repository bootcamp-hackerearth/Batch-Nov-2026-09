import re
from pathlib import Path

from sqlalchemy import text

from reporting.extensions import db


def execute_report(filename, params=None):
    # SQL filenames are selected by application code, never by API callers.
    if not isinstance(filename, str):
        raise ValueError("SQL filename must be a string")
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.sql", filename):
        raise ValueError("Unsafe SQL filename")
    if filename in {".", ".."} or "/" in filename or "\\" in filename:
        raise ValueError("Unsafe SQL filename")

    project_root = Path(__file__).resolve().parents[2]
    sql_path = project_root / "sql" / filename

    if not sql_path.is_file():
        raise FileNotFoundError("SQL report file not found")

    sql = sql_path.read_text(encoding="utf-8")
    result = db.session.execute(text(sql), params or {})
    return [dict(row) for row in result.mappings()]
