import os
import re
import secrets
import psycopg

from pathlib import Path
from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException, Header, Depends
from pydantic import BaseModel, Field
from psycopg import sql
from psycopg.rows import dict_row


# 환경변수 로딩
load_dotenv(Path(__file__).resolve().parents[1] / ".env")


# CRUD API 인증
def verify_crud_token(authorization: str = Header(default="")):

    expected_token = os.getenv("CRUD_API_TOKEN", "")

    if not expected_token:
        raise HTTPException(503, "CRUD token is not configured")

    if not secrets.compare_digest(
        authorization.encode("utf-8"),
        ("Bearer " + expected_token).encode("utf-8")
    ):
        raise HTTPException(401, "Invalid or missing CRUD token")


# CRUD Router 설정
router = APIRouter(
    prefix="/api/crud",
    tags=["CRUD"],
    dependencies=[Depends(verify_crud_token)]
)


# 데이터 입력 모델
class CrudInput(BaseModel):
    content: str = Field(min_length=1, max_length=1000)


# 개인 DB 연결
def get_connection():

    if os.getenv("CRUD_ENABLED") != "1":
        raise HTTPException(403, "CRUD is disabled")

    # Vercel Production 환경에서만 CRUD 허용
    if os.getenv("VERCEL") or os.getenv("VERCEL_ENV"):
        if os.getenv("VERCEL_ENV") != "production":
            raise HTTPException(
                403,
                "CRUD is only allowed in production"
            )

    expected_user = os.environ["DB_USER"].split(".")[0]
    expected_schema = os.environ["DB_SCHEMA"]

    # 개인 Schema 및 계정명 규칙 확인
    if not re.fullmatch(r"ax2_[a-z0-9_]+", expected_schema):
        raise HTTPException(403, "Invalid personal schema")

    if expected_user != expected_schema + "_user":
        raise HTTPException(403, "DB configuration mismatch")

    conn = psycopg.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        sslmode=os.environ["DB_SSLMODE"],
        connect_timeout=10,
        row_factory=dict_row
    )

    try:
        with conn.cursor() as cur:

            # 개인 Schema 명시적 설정
            cur.execute(
                sql.SQL(
                    "SET search_path TO {}, extensions"
                ).format(
                    sql.Identifier(expected_schema)
                )
            )

            # 실제 접속 계정 및 Schema 확인
            cur.execute(
                "SELECT current_user, current_schema()"
            )

            identity = cur.fetchone()

            if identity["current_user"] != expected_user:
                raise HTTPException(403, "DB account mismatch")

            if identity["current_schema"] != expected_schema:
                raise HTTPException(403, "DB schema mismatch")

        return conn

    except Exception:
        conn.close()
        raise


# 개인 Schema의 테스트 테이블 지정
def get_table():
    return sql.Identifier(
        os.environ["DB_SCHEMA"],
        "crud_test"
    )


# 공통 SQL 실행
def execute_query(query, params=(), fetch_all=False):

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:

                cur.execute(
                    sql.SQL(query).format(get_table()),
                    params
                )

                if fetch_all:
                    return cur.fetchall()

                return cur.fetchone()

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            503,
            "Database operation failed"
        ) from None


# HEALTH: 실제 DB 연결 검증
@router.get("/health")
def crud_health():

    try:
        with get_connection() as conn:
            return {
                "status": "ok",
                "module": "crud",
                "database_connected": True
            }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            503,
            "Database connection failed"
        ) from None


# CREATE: 데이터 등록
@router.post("", status_code=201)
def create_item(body: CrudInput):

    return execute_query(
        """
        INSERT INTO {} (content)
        VALUES (%s)
        RETURNING id, content, created_at
        """,
        (body.content,)
    )


# READ: 데이터 조회
@router.get("")
def read_items():

    return execute_query(
        """
        SELECT id, content, created_at
        FROM {}
        ORDER BY id DESC
        LIMIT 100
        """,
        fetch_all=True
    )


# UPDATE: 데이터 수정
@router.put("/{item_id}")
def update_item(item_id: int, body: CrudInput):

    result = execute_query(
        """
        UPDATE {}
        SET content = %s
        WHERE id = %s
        RETURNING id, content, created_at
        """,
        (body.content, item_id)
    )

    if result is None:
        raise HTTPException(404, "Data not found")

    return result


# DELETE: 데이터 삭제
@router.delete("/{item_id}")
def delete_item(item_id: int):

    result = execute_query(
        """
        DELETE FROM {}
        WHERE id = %s
        RETURNING id
        """,
        (item_id,)
    )

    if result is None:
        raise HTTPException(404, "Data not found")

    return {
        "deleted": True,
        "id": result["id"]
    }