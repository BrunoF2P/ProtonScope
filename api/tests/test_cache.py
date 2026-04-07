from app.core import cache


def setup_function():
    cache._cache.clear()


def test_get_or_set_cache_hits_within_ttl(monkeypatch):
    now = {"value": 1000.0}

    def fake_time():
        return now["value"]

    monkeypatch.setattr(cache, "time", fake_time)

    calls = {"count": 0}

    def factory():
        calls["count"] += 1
        return {"ok": True}

    first = cache.get_or_set_cache("k1", 30, factory)
    second = cache.get_or_set_cache("k1", 30, factory)

    assert first == {"ok": True}
    assert second == {"ok": True}
    assert calls["count"] == 1


def test_get_or_set_cache_expires(monkeypatch):
    now = {"value": 1000.0}

    def fake_time():
        return now["value"]

    monkeypatch.setattr(cache, "time", fake_time)

    calls = {"count": 0}

    def factory():
        calls["count"] += 1
        return calls["count"]

    first = cache.get_or_set_cache("k2", 5, factory)
    now["value"] = 1006.0
    second = cache.get_or_set_cache("k2", 5, factory)

    assert first == 1
    assert second == 2
    assert calls["count"] == 2


def test_invalidate_prefix_clears_matching_keys():
    cache._cache["stats:a"] = (9999999999.0, 1)
    cache._cache["stats:b"] = (9999999999.0, 2)
    cache._cache["other:c"] = (9999999999.0, 3)

    cache.invalidate_prefix("stats:")

    assert "stats:a" not in cache._cache
    assert "stats:b" not in cache._cache
    assert "other:c" in cache._cache
