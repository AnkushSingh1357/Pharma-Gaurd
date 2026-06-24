from __future__ import annotations

import os
from collections.abc import Iterable

import psycopg
import pytest


DEFAULT_DSN = "dbname=ai_knowledge_spine host=localhost"
EXPECTED_TABLES = {
    "sources",
    "source_versions",
    "chunks",
    "claims",
    "claim_evidence_links",
    "evidence_assessments",
    "diseases",
    "molecules",
    "chunk_embeddings",
}
EXPECTED_VIEWS = {"latest_evidence_assessments"}
EXPECTED_ALEMBIC_VERSION = "20260521_1000"


def _dsn() -> str:
    return os.getenv("AKS_DATABASE_DSN") or os.getenv("AKS_DATABASE_URL") or os.getenv("DATABASE_URL") or DEFAULT_DSN


def _fetch_single_column(cur: psycopg.Cursor, query: str, params: Iterable | None = None) -> list[str]:
    cur.execute(query, params or ())
    return [row[0] for row in cur.fetchall()]


@pytest.mark.integration
def test_repo_baseline_schema_present_in_postgres() -> None:
    try:
        conn = psycopg.connect(_dsn())
    except Exception as exc:  # pragma: no cover - environment-specific skip path
        pytest.skip(f"PostgreSQL not reachable for integration check: {exc}")

    with conn:
        with conn.cursor() as cur:
            tables = set(
                _fetch_single_column(
                    cur,
                    """
                    select table_name
                    from information_schema.tables
                    where table_schema='public'
                    """,
                )
            )
            views = set(
                _fetch_single_column(
                    cur,
                    """
                    select table_name
                    from information_schema.views
                    where table_schema='public'
                    """,
                )
            )
            alembic_versions = _fetch_single_column(cur, "select version_num from alembic_version")

    missing_tables = sorted(EXPECTED_TABLES - tables)
    missing_views = sorted(EXPECTED_VIEWS - views)

    assert not missing_tables, f"Missing expected tables: {missing_tables}"
    assert not missing_views, f"Missing expected views: {missing_views}"
    assert alembic_versions == [EXPECTED_ALEMBIC_VERSION]


@pytest.mark.integration
def test_latest_evidence_view_is_queryable() -> None:
    try:
        conn = psycopg.connect(_dsn())
    except Exception as exc:  # pragma: no cover - environment-specific skip path
        pytest.skip(f"PostgreSQL not reachable for integration check: {exc}")

    with conn:
        with conn.cursor() as cur:
            cur.execute("select count(*) from latest_evidence_assessments")
            count = cur.fetchone()[0]

    assert count >= 0
