from nightly_sim import (BRANDS, KINDS, FakeAdsApi, bad_night, find_gaps,
                         guarded_nightly, naive_nightly)


def test_naive_job_drops_a_brand_without_a_trace():
    cache = naive_nightly(FakeAdsApi(bad_night()), "2026-01-02")
    for kind in KINDS:
        assert "Indigo Loom" not in cache["data"][kind]
        assert "Marigold Home" in cache["data"][kind]
    assert cache["outcomes"] == {}          # nothing recorded per brand
    assert len(find_gaps(cache)) == 4       # but the check catches all four


def test_guarded_job_keeps_last_nights_data_and_says_so():
    yesterday = guarded_nightly(FakeAdsApi(), "2026-01-01")
    cache = guarded_nightly(FakeAdsApi(bad_night()), "2026-01-02", previous=yesterday)
    for kind in KINDS:
        assert cache["data"][kind]["Indigo Loom"]["from"] == "2026-01-01"
        assert "kept data from 2026-01-01" in cache["outcomes"][("Indigo Loom", kind)]
    assert all("stale" in gap for gap in find_gaps(cache))


def test_throttling_is_retried_until_it_works():
    api = FakeAdsApi({("Indigo Loom", "srchTerm"): ["THROTTLED", "THROTTLED"]})
    cache = guarded_nightly(api, "2026-01-02")
    assert find_gaps(cache) == []
    assert api.calls == len(BRANDS) * len(KINDS) + 2


def test_a_failed_report_is_asked_for_once_more():
    api = FakeAdsApi({("Marigold Home", "placement"): ["FAILED"]})
    cache = guarded_nightly(api, "2026-01-02")
    assert cache["outcomes"][("Marigold Home", "placement")] == "ok"


def test_first_ever_run_with_no_history_reports_no_data():
    cache = guarded_nightly(FakeAdsApi(bad_night()), "2026-01-02", previous=None)
    assert cache["outcomes"][("Indigo Loom", "adGroup")] == "no data (FAILED)"
    assert len(find_gaps(cache)) == 4
