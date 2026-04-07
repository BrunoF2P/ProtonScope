import os
from pathlib import Path

import polars as pl
import psycopg

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://reports:reports@localhost:5432/reports")
WORKSPACE_ROOT = Path("/workspace") if Path("/workspace").exists() else Path(__file__).resolve().parents[2]
NORMALIZED_PARQUET_PATH = os.getenv("NORMALIZED_PARQUET_PATH", str(WORKSPACE_ROOT / "data/reports_normalized.parquet"))


def copy_df(cur: psycopg.Cursor, sql: str, rows: list[tuple]) -> None:
    if not rows:
        return
    with cur.copy(sql) as copy:
        for row in rows:
            copy.write_row(row)


def main() -> None:
    df = pl.read_parquet(NORMALIZED_PARQUET_PATH)

    summary = df.select(
        [
            pl.len().alias("total_reports"),
            pl.col("app_id").n_unique().alias("unique_apps"),
            pl.col("os").n_unique().alias("unique_os"),
            pl.col("gpu").n_unique().alias("unique_gpus"),
            pl.col("month").min().alias("first_month"),
            pl.col("month").max().alias("last_month"),
        ]
    )

    monthly = (
        df.group_by("month")
        .agg(
            [
                pl.len().alias("total_reports"),
                (pl.col("verdict") == "yes").sum().alias("yes_reports"),
                (pl.col("verdict") == "no").sum().alias("no_reports"),
                (pl.col("verdict") == "missing").sum().alias("missing_reports"),
            ]
        )
        .sort("month")
    )

    app_stats = (
        df.group_by(["app_id", "app_title"])
        .agg(
            [
                pl.len().alias("total_reports"),
                (pl.col("verdict") == "yes").sum().alias("yes_reports"),
                (pl.col("verdict") == "no").sum().alias("no_reports"),
            ]
        )
        .with_columns((pl.col("yes_reports") / pl.col("total_reports") * 100).round(2).alias("success_rate"))
    )

    os_stats = (
        df.group_by("os")
        .agg(
            [
                pl.len().alias("total_reports"),
                (pl.col("verdict") == "yes").sum().alias("yes_reports"),
                (pl.col("verdict") == "no").sum().alias("no_reports"),
            ]
        )
        .with_columns((pl.col("yes_reports") / pl.col("total_reports") * 100).round(2).alias("success_rate"))
    )

    gpu_stats = (
        df.group_by("gpu")
        .agg(
            [
                pl.len().alias("total_reports"),
                (pl.col("verdict") == "yes").sum().alias("yes_reports"),
                (pl.col("verdict") == "no").sum().alias("no_reports"),
            ]
        )
        .with_columns((pl.col("yes_reports") / pl.col("total_reports") * 100).round(2).alias("success_rate"))
    )

    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE TABLE stats_summary, stats_monthly, stats_app, stats_os, stats_gpu")

            s = summary.row(0)
            cur.execute(
                """
                INSERT INTO stats_summary
                (total_reports, unique_apps, unique_os, unique_gpus, first_month, last_month)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                s,
            )

            monthly_rows = [tuple(r) for r in monthly.rows()]
            copy_df(
                cur,
                "COPY stats_monthly (month, total_reports, yes_reports, no_reports, missing_reports) FROM STDIN",
                monthly_rows,
            )

            app_rows = [tuple(r) for r in app_stats.rows()]
            copy_df(
                cur,
                "COPY stats_app (app_id, app_title, total_reports, yes_reports, no_reports, success_rate) FROM STDIN",
                app_rows,
            )

            os_rows = [tuple(r) for r in os_stats.rows()]
            copy_df(
                cur,
                "COPY stats_os (os, total_reports, yes_reports, no_reports, success_rate) FROM STDIN",
                os_rows,
            )

            gpu_rows = [tuple(r) for r in gpu_stats.rows()]
            copy_df(
                cur,
                "COPY stats_gpu (gpu, total_reports, yes_reports, no_reports, success_rate) FROM STDIN",
                gpu_rows,
            )

        conn.commit()

    print("Carga concluida no Postgres")


if __name__ == "__main__":
    main()
