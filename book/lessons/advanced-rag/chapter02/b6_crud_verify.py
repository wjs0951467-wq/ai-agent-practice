"""Independent read-only verification of the CRUD test row (separate connection, SELECT only).

Usage: python b6_crud_verify.py <MARKER>
Prints one JSON line: test rows carrying the marker, plus count/md5 of all OTHER rows so that untouched
pre-existing data can be proven unchanged. Row contents of other rows are never printed.
"""
import json
import os
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[4] / "practice" / "advanced-rag" / "instructor-starter-kit"
sys.path.insert(0, str(KIT))
os.chdir(KIT)

from dotenv import load_dotenv  # noqa: E402

load_dotenv(KIT / ".env", override=False)

from psycopg import sql  # noqa: E402
from psycopg.rows import dict_row  # noqa: E402

from scripts.personal_db import connect_personal_db  # noqa: E402

marker = sys.argv[1] if len(sys.argv) > 1 else ""
if not marker.startswith("B6-CRUD-"):
    sys.exit("usage: b6_crud_verify.py B6-CRUD-<unique>")

with connect_personal_db(read_only=True) as (conn, schema):
    table = sql.Identifier(schema, "crud_test")
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(sql.SQL("SELECT id, content FROM {} WHERE starts_with(content, %s) ORDER BY id").format(table), (marker,))
        mine = cur.fetchall()
        cur.execute(sql.SQL(
            "SELECT count(*) AS n, md5(coalesce(string_agg(id::text || ':' || content, ',' ORDER BY id), '')) AS h "
            "FROM {} WHERE NOT starts_with(content, %s)").format(table), (marker,))
        others = cur.fetchone()
print(json.dumps({"test_rows": mine, "others": {"count": others["n"], "md5": others["h"]}}, ensure_ascii=False))
