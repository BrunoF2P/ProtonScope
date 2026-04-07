from sqlalchemy import create_engine, text

from app.services.stats_service import StatsService


def seed_db(engine):
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE stats_summary (
                  total_reports INTEGER,
                  unique_apps INTEGER,
                  unique_os INTEGER,
                  unique_gpus INTEGER,
                  first_month TEXT,
                  last_month TEXT
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE stats_monthly (
                  month TEXT,
                  total_reports INTEGER,
                  yes_reports INTEGER,
                  no_reports INTEGER,
                  missing_reports INTEGER
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE stats_app (
                  app_id TEXT,
                  app_title TEXT,
                  total_reports INTEGER,
                  yes_reports INTEGER,
                  no_reports INTEGER,
                  success_rate REAL
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE stats_os (
                  os TEXT,
                  total_reports INTEGER,
                  yes_reports INTEGER,
                  no_reports INTEGER,
                  success_rate REAL
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE stats_gpu (
                  gpu TEXT,
                  total_reports INTEGER,
                  yes_reports INTEGER,
                  no_reports INTEGER,
                  success_rate REAL
                )
                """
            )
        )

        conn.execute(text("INSERT INTO stats_summary VALUES (1000, 3, 3, 3, '2026-01', '2026-03')"))
        conn.execute(
            text(
                """
                INSERT INTO stats_monthly VALUES
                ('2026-03', 400, 350, 50, 0),
                ('2026-02', 350, 300, 50, 0),
                ('2026-01', 250, 200, 50, 0)
                """
            )
        )
        conn.execute(
            text(
                """
                INSERT INTO stats_app VALUES
                ('100', 'Alpha', 500, 450, 50, 90.0),
                ('200', 'Beta', 200, 180, 20, 90.0),
                ('300', 'Gamma', 50, 45, 5, 90.0),
                ('400', 'Delta', 150, 100, 50, 66.67)
                """
            )
        )
        conn.execute(
            text(
                """
                INSERT INTO stats_os VALUES
                ('Arch Linux', 400, 320, 80, 80.0),
                ('SteamOS Holo', 500, 450, 50, 90.0),
                ('Ubuntu', 80, 60, 20, 75.0)
                """
            )
        )
        conn.execute(
            text(
                """
                INSERT INTO stats_gpu VALUES
                ('NVIDIA RTX 3060', 300, 250, 50, 83.33),
                ('AMD RX 6700', 120, 90, 30, 75.0)
                """
            )
        )


def make_service() -> StatsService:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    seed_db(engine)
    return StatsService(engine)


def test_get_top_apps_sort_and_offset():
    service = make_service()
    rows = service.get_top_apps(limit=2, offset=1, sort_by="total_reports", sort_dir="desc")

    assert len(rows) == 2
    assert rows[0]["app_id"] == "200"
    assert rows[1]["app_id"] == "400"


def test_count_apps_with_min_reports_filter():
    service = make_service()

    assert service.count_apps() == 4
    assert service.count_apps(min_reports=150) == 3


def test_get_best_os_and_count_os():
    service = make_service()

    best = service.get_best_os(min_reports=100, limit=1, offset=0, sort_by="success_rate", sort_dir="desc")

    assert best[0]["os"] == "SteamOS Holo"
    assert service.count_os() == 3
    assert service.count_os(min_reports=100) == 2


def test_get_gpu_by_name_and_count_gpu():
    service = make_service()

    assert service.get_gpu_by_name("NVIDIA RTX 3060") is not None
    assert service.get_gpu_by_name("missing") is None
    assert service.count_gpu() == 2
    assert service.count_gpu(min_reports=200) == 1


def test_monthly_filtered_with_offset_and_count():
    service = make_service()

    rows = service.get_monthly_filtered(limit=1, offset=1, from_month=None, to_month=None)
    assert len(rows) == 1
    assert rows[0]["month"] == "2026-02"

    assert service.count_monthly() == 3
    assert service.count_monthly(from_month="2026-02") == 2
    assert service.count_monthly(to_month="2026-02") == 2
