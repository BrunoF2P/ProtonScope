import os
from pathlib import Path

import duckdb

WORKSPACE_ROOT = Path("/workspace") if Path("/workspace").exists() else Path(__file__).resolve().parents[2]
NORMALIZED_PARQUET_PATH = os.getenv("NORMALIZED_PARQUET_PATH", str(WORKSPACE_ROOT / "data/reports_normalized.parquet"))
AGGREGATED_PARQUET_PATH = os.getenv("AGGREGATED_PARQUET_PATH", str(WORKSPACE_ROOT / "data/reports_aggregated.parquet"))


def main() -> None:
    con = duckdb.connect()
    normalized_path = NORMALIZED_PARQUET_PATH.replace("'", "''")
    aggregated_path = AGGREGATED_PARQUET_PATH.replace("'", "''")

    con.execute(
        f"""
        CREATE OR REPLACE VIEW reports AS
        SELECT * FROM read_parquet('{normalized_path}');
        """
    )

    con.execute(
        f"""
        COPY (
          SELECT
            month,
            COUNT(*) AS total_reports,
            SUM(CASE WHEN verdict = 'yes' THEN 1 ELSE 0 END) AS yes_reports,
            SUM(CASE WHEN verdict = 'no' THEN 1 ELSE 0 END) AS no_reports,
            SUM(CASE WHEN verdict = 'missing' THEN 1 ELSE 0 END) AS missing_reports,
            'monthly' AS metric_type,
            NULL::VARCHAR AS dimension_key,
            NULL::VARCHAR AS dimension_value
          FROM reports
          GROUP BY month

          UNION ALL

          SELECT
            NULL::VARCHAR AS month,
            COUNT(*) AS total_reports,
            SUM(CASE WHEN verdict = 'yes' THEN 1 ELSE 0 END) AS yes_reports,
            SUM(CASE WHEN verdict = 'no' THEN 1 ELSE 0 END) AS no_reports,
            SUM(CASE WHEN verdict = 'missing' THEN 1 ELSE 0 END) AS missing_reports,
            'summary' AS metric_type,
            NULL::VARCHAR AS dimension_key,
            NULL::VARCHAR AS dimension_value
          FROM reports

          UNION ALL

          SELECT
            NULL::VARCHAR AS month,
            COUNT(*) AS total_reports,
            SUM(CASE WHEN verdict = 'yes' THEN 1 ELSE 0 END) AS yes_reports,
            SUM(CASE WHEN verdict = 'no' THEN 1 ELSE 0 END) AS no_reports,
            SUM(CASE WHEN verdict = 'missing' THEN 1 ELSE 0 END) AS missing_reports,
            'app' AS metric_type,
            app_id AS dimension_key,
            app_title AS dimension_value
          FROM reports
          GROUP BY app_id, app_title

          UNION ALL

          SELECT
            NULL::VARCHAR AS month,
            COUNT(*) AS total_reports,
            SUM(CASE WHEN verdict = 'yes' THEN 1 ELSE 0 END) AS yes_reports,
            SUM(CASE WHEN verdict = 'no' THEN 1 ELSE 0 END) AS no_reports,
            SUM(CASE WHEN verdict = 'missing' THEN 1 ELSE 0 END) AS missing_reports,
            'os' AS metric_type,
            os AS dimension_key,
            os AS dimension_value
          FROM reports
          GROUP BY os

          UNION ALL

          SELECT
            NULL::VARCHAR AS month,
            COUNT(*) AS total_reports,
            SUM(CASE WHEN verdict = 'yes' THEN 1 ELSE 0 END) AS yes_reports,
            SUM(CASE WHEN verdict = 'no' THEN 1 ELSE 0 END) AS no_reports,
            SUM(CASE WHEN verdict = 'missing' THEN 1 ELSE 0 END) AS missing_reports,
            'gpu' AS metric_type,
            gpu AS dimension_key,
            gpu AS dimension_value
          FROM reports
          GROUP BY gpu
        ) TO '{aggregated_path}' (FORMAT PARQUET);
        """
    )

    print(f"Parquet agregado salvo em: {AGGREGATED_PARQUET_PATH}")


if __name__ == "__main__":
    main()
