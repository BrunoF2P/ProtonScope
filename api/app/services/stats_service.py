from sqlalchemy import text
from sqlalchemy.engine import Engine


class StatsService:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def get_summary(self) -> dict | None:
        query = text(
            """
            SELECT
              total_reports,
              unique_apps,
              unique_os,
              unique_gpus,
              first_month,
              last_month
            FROM stats_summary
            LIMIT 1
            """
        )
        with self.engine.connect() as conn:
            row = conn.execute(query).mappings().first()
        return dict(row) if row else None

    def get_monthly(self, limit: int) -> list[dict]:
        query = text(
            """
            SELECT month, total_reports, yes_reports, no_reports, missing_reports
            FROM stats_monthly
            ORDER BY month DESC
            LIMIT :limit
            """
        )
        with self.engine.connect() as conn:
            rows = conn.execute(query, {"limit": limit}).mappings().all()
        return [dict(row) for row in rows]

    def get_monthly_filtered(
        self,
        limit: int,
        offset: int,
        from_month: str | None,
        to_month: str | None,
    ) -> list[dict]:
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit, "offset": offset}
        if from_month:
            clauses.append("month >= :from_month")
            params["from_month"] = from_month
        if to_month:
            clauses.append("month <= :to_month")
            params["to_month"] = to_month

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        query = text(
            f"""
            SELECT month, total_reports, yes_reports, no_reports, missing_reports
            FROM stats_monthly
            {where_sql}
            ORDER BY month DESC
            LIMIT :limit
            OFFSET :offset
            """
        )
        with self.engine.connect() as conn:
            rows = conn.execute(query, params).mappings().all()
        return [dict(row) for row in rows]

    def count_monthly(self, from_month: str | None = None, to_month: str | None = None) -> int:
        clauses: list[str] = []
        params: dict[str, object] = {}
        if from_month:
            clauses.append("month >= :from_month")
            params["from_month"] = from_month
        if to_month:
            clauses.append("month <= :to_month")
            params["to_month"] = to_month

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        query = text(
            f"""
            SELECT COUNT(*) AS total
            FROM stats_monthly
            {where_sql}
            """
        )
        with self.engine.connect() as conn:
            row = conn.execute(query, params).mappings().first()
        return int(row["total"]) if row else 0

    def get_top_apps(
        self,
        limit: int,
        offset: int = 0,
        sort_by: str = "total_reports",
        sort_dir: str = "desc",
    ) -> list[dict]:
        sort_map = {
            "total_reports": "total_reports",
            "success_rate": "success_rate",
        }
        sort_field = sort_map.get(sort_by, "total_reports")
        direction = "ASC" if sort_dir == "asc" else "DESC"
        query = text(
            f"""
            SELECT app_id, app_title, total_reports, yes_reports, no_reports, success_rate
            FROM stats_app
            ORDER BY {sort_field} {direction}, total_reports DESC
            LIMIT :limit
            OFFSET :offset
            """
        )
        with self.engine.connect() as conn:
            rows = conn.execute(query, {"limit": limit, "offset": offset}).mappings().all()
        return [dict(row) for row in rows]

    def count_apps(self, min_reports: int | None = None) -> int:
        if min_reports is None:
            query = text("SELECT COUNT(*) AS total FROM stats_app")
            params: dict[str, object] = {}
        else:
            query = text("SELECT COUNT(*) AS total FROM stats_app WHERE total_reports >= :min_reports")
            params = {"min_reports": min_reports}

        with self.engine.connect() as conn:
            row = conn.execute(query, params).mappings().first()
        return int(row["total"]) if row else 0

    def get_top_os(
        self,
        limit: int,
        offset: int = 0,
        sort_by: str = "total_reports",
        sort_dir: str = "desc",
    ) -> list[dict]:
        sort_map = {
            "total_reports": "total_reports",
            "success_rate": "success_rate",
        }
        sort_field = sort_map.get(sort_by, "total_reports")
        direction = "ASC" if sort_dir == "asc" else "DESC"
        query = text(
            f"""
            SELECT os, total_reports, yes_reports, no_reports, success_rate
            FROM stats_os
            ORDER BY {sort_field} {direction}, total_reports DESC
            LIMIT :limit
            OFFSET :offset
            """
        )
        with self.engine.connect() as conn:
            rows = conn.execute(query, {"limit": limit, "offset": offset}).mappings().all()
        return [dict(row) for row in rows]

    def count_os(self, min_reports: int | None = None) -> int:
        if min_reports is None:
            query = text("SELECT COUNT(*) AS total FROM stats_os")
            params: dict[str, object] = {}
        else:
            query = text("SELECT COUNT(*) AS total FROM stats_os WHERE total_reports >= :min_reports")
            params = {"min_reports": min_reports}

        with self.engine.connect() as conn:
            row = conn.execute(query, params).mappings().first()
        return int(row["total"]) if row else 0

    def get_best_os(
        self,
        min_reports: int,
        limit: int,
        offset: int = 0,
        sort_by: str = "success_rate",
        sort_dir: str = "desc",
    ) -> list[dict]:
        sort_map = {
            "success_rate": "success_rate",
            "total_reports": "total_reports",
        }
        sort_field = sort_map.get(sort_by, "success_rate")
        direction = "ASC" if sort_dir == "asc" else "DESC"
        query = text(
            f"""
            SELECT os, total_reports, yes_reports, no_reports, success_rate
            FROM stats_os
            WHERE total_reports >= :min_reports
            ORDER BY {sort_field} {direction}, total_reports DESC
            LIMIT :limit
            OFFSET :offset
            """
        )
        with self.engine.connect() as conn:
            rows = conn.execute(
                query,
                {"min_reports": min_reports, "limit": limit, "offset": offset},
            ).mappings().all()
        return [dict(row) for row in rows]

    def get_top_gpu(
        self,
        limit: int,
        offset: int = 0,
        sort_by: str = "total_reports",
        sort_dir: str = "desc",
    ) -> list[dict]:
        sort_map = {
            "total_reports": "total_reports",
            "success_rate": "success_rate",
        }
        sort_field = sort_map.get(sort_by, "total_reports")
        direction = "ASC" if sort_dir == "asc" else "DESC"
        query = text(
            f"""
            SELECT gpu, total_reports, yes_reports, no_reports, success_rate
            FROM stats_gpu
            ORDER BY {sort_field} {direction}, total_reports DESC
            LIMIT :limit
            OFFSET :offset
            """
        )
        with self.engine.connect() as conn:
            rows = conn.execute(query, {"limit": limit, "offset": offset}).mappings().all()
        return [dict(row) for row in rows]

    def count_gpu(self, min_reports: int | None = None) -> int:
        if min_reports is None:
            query = text("SELECT COUNT(*) AS total FROM stats_gpu")
            params: dict[str, object] = {}
        else:
            query = text("SELECT COUNT(*) AS total FROM stats_gpu WHERE total_reports >= :min_reports")
            params = {"min_reports": min_reports}

        with self.engine.connect() as conn:
            row = conn.execute(query, params).mappings().first()
        return int(row["total"]) if row else 0

    def get_best_gpu(
        self,
        min_reports: int,
        limit: int,
        offset: int = 0,
        sort_by: str = "success_rate",
        sort_dir: str = "desc",
    ) -> list[dict]:
        sort_map = {
            "success_rate": "success_rate",
            "total_reports": "total_reports",
        }
        sort_field = sort_map.get(sort_by, "success_rate")
        direction = "ASC" if sort_dir == "asc" else "DESC"
        query = text(
            f"""
            SELECT gpu, total_reports, yes_reports, no_reports, success_rate
            FROM stats_gpu
            WHERE total_reports >= :min_reports
            ORDER BY {sort_field} {direction}, total_reports DESC
            LIMIT :limit
            OFFSET :offset
            """
        )
        with self.engine.connect() as conn:
            rows = conn.execute(
                query,
                {"min_reports": min_reports, "limit": limit, "offset": offset},
            ).mappings().all()
        return [dict(row) for row in rows]

    def get_gpu_by_name(self, gpu_name: str) -> dict | None:
        query = text(
            """
            SELECT gpu, total_reports, yes_reports, no_reports, success_rate
            FROM stats_gpu
            WHERE gpu = :gpu_name
            LIMIT 1
            """
        )
        with self.engine.connect() as conn:
            row = conn.execute(query, {"gpu_name": gpu_name}).mappings().first()
        return dict(row) if row else None

    def get_best_apps(
        self,
        min_reports: int,
        limit: int,
        offset: int = 0,
        sort_by: str = "success_rate",
        sort_dir: str = "desc",
    ) -> list[dict]:
        sort_map = {
            "success_rate": "success_rate",
            "total_reports": "total_reports",
        }
        sort_field = sort_map.get(sort_by, "success_rate")
        direction = "ASC" if sort_dir == "asc" else "DESC"
        query = text(
            f"""
            SELECT app_id, app_title, total_reports, yes_reports, no_reports, success_rate
            FROM stats_app
            WHERE total_reports >= :min_reports
            ORDER BY {sort_field} {direction}, total_reports DESC
            LIMIT :limit
            OFFSET :offset
            """
        )
        with self.engine.connect() as conn:
            rows = conn.execute(
                query,
                {"min_reports": min_reports, "limit": limit, "offset": offset},
            ).mappings().all()
        return [dict(row) for row in rows]

    def get_os_by_name(self, os_name: str) -> dict | None:
        query = text(
            """
            SELECT os, total_reports, yes_reports, no_reports, success_rate
            FROM stats_os
            WHERE os = :os_name
            LIMIT 1
            """
        )
        with self.engine.connect() as conn:
            row = conn.execute(query, {"os_name": os_name}).mappings().first()
        return dict(row) if row else None

    def get_insights(self, min_reports: int) -> dict:
        most_used_os = self.get_top_os(limit=1)
        most_used_gpu = self.get_top_gpu(limit=1)
        best_os = self.get_best_os(min_reports=min_reports, limit=1)
        best_app = self.get_best_apps(min_reports=min_reports, limit=1)
        return {
            "min_reports": min_reports,
            "most_used_os": most_used_os[0] if most_used_os else None,
            "best_os": best_os[0] if best_os else None,
            "most_used_gpu": most_used_gpu[0] if most_used_gpu else None,
            "best_app": best_app[0] if best_app else None,
        }
