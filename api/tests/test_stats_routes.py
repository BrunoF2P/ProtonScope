from fastapi.testclient import TestClient

from app.db import get_stats_service
from app.main import app


class FakeService:
    def get_summary(self):
        return {
            "total_reports": 100,
            "unique_apps": 10,
            "unique_os": 3,
            "unique_gpus": 5,
            "first_month": "2026-01",
            "last_month": "2026-03",
        }

    def get_monthly_filtered(self, limit, offset, from_month, to_month):
        return [
            {
                "month": "2026-03",
                "total_reports": 30,
                "yes_reports": 25,
                "no_reports": 5,
                "missing_reports": 0,
            }
        ]

    def count_monthly(self, from_month=None, to_month=None):
        return 77

    def get_top_apps(self, **kwargs):
        return [
            {
                "app_id": "1",
                "app_title": "App One",
                "total_reports": 20,
                "yes_reports": 15,
                "no_reports": 5,
                "success_rate": 75.0,
            }
        ]

    def count_apps(self, min_reports=None):
        if min_reports:
            return 1
        return 42

    def get_best_apps(self, **kwargs):
        return [
            {
                "app_id": "2",
                "app_title": "App Two",
                "total_reports": 60,
                "yes_reports": 55,
                "no_reports": 5,
                "success_rate": 91.67,
            }
        ]

    def get_top_os(self, **kwargs):
        return [
            {
                "os": "Arch Linux",
                "total_reports": 40,
                "yes_reports": 30,
                "no_reports": 10,
                "success_rate": 75.0,
            }
        ]

    def count_os(self, min_reports=None):
        if min_reports:
            return 1
        return 18

    def get_best_os(self, **kwargs):
        return [
            {
                "os": "SteamOS Holo",
                "total_reports": 50,
                "yes_reports": 45,
                "no_reports": 5,
                "success_rate": 90.0,
            }
        ]

    def get_top_gpu(self, **kwargs):
        return [
            {
                "gpu": "GPU X",
                "total_reports": 50,
                "yes_reports": 40,
                "no_reports": 10,
                "success_rate": 80.0,
            }
        ]

    def count_gpu(self, min_reports=None):
        if min_reports:
            return 1
        return 25

    def get_best_gpu(self, **kwargs):
        return [
            {
                "gpu": "GPU Y",
                "total_reports": 45,
                "yes_reports": 42,
                "no_reports": 3,
                "success_rate": 93.33,
            }
        ]

    def get_os_by_name(self, os_name):
        if os_name == "missing":
            return None
        return {
            "os": os_name,
            "total_reports": 100,
            "yes_reports": 85,
            "no_reports": 15,
            "success_rate": 85.0,
        }

    def get_gpu_by_name(self, gpu_name):
        if gpu_name == "missing":
            return None
        return {
            "gpu": gpu_name,
            "total_reports": 80,
            "yes_reports": 64,
            "no_reports": 16,
            "success_rate": 80.0,
        }

    def get_insights(self, min_reports):
        return {
            "min_reports": min_reports,
            "most_used_os": {
                "os": "Arch Linux",
                "total_reports": 100,
                "yes_reports": 80,
                "no_reports": 20,
                "success_rate": 80.0,
            },
            "best_os": {
                "os": "SteamOS Holo",
                "total_reports": 80,
                "yes_reports": 74,
                "no_reports": 6,
                "success_rate": 92.5,
            },
            "most_used_gpu": {
                "gpu": "GPU X",
                "total_reports": 90,
                "yes_reports": 72,
                "no_reports": 18,
                "success_rate": 80.0,
            },
            "best_app": {
                "app_id": "2",
                "app_title": "App Two",
                "total_reports": 60,
                "yes_reports": 55,
                "no_reports": 5,
                "success_rate": 91.67,
            },
        }


client = TestClient(app)


def setup_function():
    app.dependency_overrides[get_stats_service] = lambda: FakeService()


def teardown_function():
    app.dependency_overrides.clear()


def test_monthly_rejects_invalid_range():
    response = client.get("/api/v1/stats/monthly?from_month=2026-04&to_month=2026-03")
    assert response.status_code == 400


def test_monthly_returns_paginated_envelope():
    response = client.get("/api/v1/stats/monthly?limit=10&offset=20")
    assert response.status_code == 200
    payload = response.json()
    assert isinstance(payload["items"], list)
    assert payload["pagination"]["total"] == 77
    assert payload["pagination"]["offset"] == 20
    assert payload["pagination"]["limit"] == 10
    assert payload["pagination"]["next_offset"] == 30


def test_benchmark_returns_estimate():
    response = client.get("/api/v1/stats/benchmark?os_name=Arch%20Linux&gpu_name=GPU%20X")
    assert response.status_code == 200
    payload = response.json()
    assert payload["estimated_success_rate"] is not None
    assert payload["confidence"] in {"low", "medium", "high"}


def test_recommendation_balanced():
    response = client.get("/api/v1/stats/recommendation?profile=balanced&min_reports=50")
    assert response.status_code == 200
    payload = response.json()
    assert payload["recommended_os"] is not None
    assert payload["recommended_gpu"] is not None


def test_apps_top_supports_pagination_sort_params():
    response = client.get("/api/v1/stats/apps/top?limit=5&offset=10&sort_by=success_rate&sort_dir=asc")
    assert response.status_code == 200
    payload = response.json()
    assert isinstance(payload["items"], list)
    assert payload["pagination"]["total"] == 42
    assert payload["pagination"]["offset"] == 10
    assert payload["pagination"]["limit"] == 5
    assert payload["pagination"]["next_offset"] == 15
