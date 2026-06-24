from pathlib import Path

from database.schema_manifest import BASELINE_SQL_FILES, iter_baseline_paths


def test_baseline_manifest_points_to_existing_sql_files() -> None:
    paths = iter_baseline_paths()
    assert paths, "Baseline manifest must not be empty."
    for path in paths:
        assert path.exists(), f"Missing baseline schema file: {path}"


def test_baseline_manifest_order_starts_with_source_registry() -> None:
    assert BASELINE_SQL_FILES[0] == "source_registry.sql"
    assert "claims.sql" in BASELINE_SQL_FILES
    assert "graph_support.sql" in BASELINE_SQL_FILES
    assert Path(iter_baseline_paths()[-1]).name == "evidence_runtime_views.sql"
