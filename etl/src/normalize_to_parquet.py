import os
from pathlib import Path

import duckdb

WORKSPACE_ROOT = Path("/workspace") if Path("/workspace").exists() else Path(__file__).resolve().parents[2]
RAW_JSON_PATH = os.getenv("RAW_JSON_PATH", str(WORKSPACE_ROOT / "data/raw/latest/reports_piiremoved.json"))
NORMALIZED_PARQUET_PATH = os.getenv("NORMALIZED_PARQUET_PATH", str(WORKSPACE_ROOT / "data/reports_normalized.parquet"))


def main() -> None:
    if not os.path.exists(RAW_JSON_PATH):
        raise FileNotFoundError(f"JSON nao encontrado: {RAW_JSON_PATH}")

    os.makedirs(os.path.dirname(NORMALIZED_PARQUET_PATH), exist_ok=True)

    con = duckdb.connect()
    raw_path = RAW_JSON_PATH.replace("'", "''")
    out_path = NORMALIZED_PARQUET_PATH.replace("'", "''")

    con.execute(
        f"""
        COPY (
          SELECT
            COALESCE(json_extract_string(to_json(app), '$.steam.appId'), 'unknown') AS app_id,
            COALESCE(json_extract_string(to_json(app), '$.title'), 'unknown') AS app_title,
            COALESCE(json_extract_string(to_json(responses), '$.verdict'), 'missing') AS verdict,
            COALESCE(json_extract_string(to_json(responses), '$.variant'), 'missing') AS variant,
            json_extract_string(to_json(responses), '$.protonVersion') AS proton_version,
            CAST("timestamp" AS BIGINT) AS timestamp,
            COALESCE(json_extract_string(to_json(systemInfo), '$.os'), 'missing') AS os,
            COALESCE(json_extract_string(to_json(systemInfo), '$.gpu'), 'missing') AS gpu,
            COALESCE(json_extract_string(to_json(systemInfo), '$.kernel'), 'missing') AS kernel,
            strftime(to_timestamp(CAST("timestamp" AS BIGINT)), '%Y-%m') AS month,
            CASE WHEN COALESCE(json_extract_string(to_json(responses), '$.verdict'), '') = 'yes' THEN 1 ELSE 0 END AS success_flag,
            CAST(CURRENT_TIMESTAMP AS VARCHAR) AS ingested_at
          FROM read_json_auto('{raw_path}', format='array', union_by_name=true, ignore_errors=true)
        ) TO '{out_path}' (FORMAT PARQUET)
        """,
    )

    print(f"Parquet normalizado salvo em: {NORMALIZED_PARQUET_PATH}")


if __name__ == "__main__":
    main()
