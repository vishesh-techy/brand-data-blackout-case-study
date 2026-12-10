"""A small simulation of the failure I found, and of the fix I asked for.

Nothing here is company code or company data. Two made-up brands, a fake ads
API that misbehaves on purpose, and two versions of a nightly job:

  naive_nightly    asks for each report once and skips anything that fails.
                   This is the pattern that makes a brand vanish without a trace.
  guarded_nightly  the four guards from my fix plan: retry when throttled,
                   re-ask a failed report once, keep last night's data if a
                   brand still doesn't arrive, and write down what happened.

Run it:  python nightly_sim.py
"""

from __future__ import annotations

BRANDS = ["Indigo Loom", "Marigold Home"]
KINDS = ["adGroup", "srchTerm", "targeting", "placement"]
RETRYABLE = {"THROTTLED", "SERVER_ERROR"}   # a 429 or 5xx: worth asking again
GAVE_UP = {"FAILED", "CANCELLED"}           # the report itself died


class FakeAdsApi:
    """Returns scripted answers per (brand, kind). Anything not scripted works."""

    def __init__(self, script: dict[tuple[str, str], list[str]] | None = None):
        self.script = {k: list(v) for k, v in (script or {}).items()}
        self.calls = 0

    def request_report(self, brand: str, kind: str) -> tuple[str, list[dict]]:
        self.calls += 1
        queue = self.script.get((brand, kind), [])
        status = queue.pop(0) if queue else "COMPLETED"
        rows = [{"spend": 25.0}] * 40 if status == "COMPLETED" else []
        return status, rows


def naive_nightly(api: FakeAdsApi, day: str) -> dict:
    """One ask per report. A failure is skipped, and only the last error survives."""
    cache = {"day": day, "data": {k: {} for k in KINDS}, "last_error": None, "outcomes": {}}
    for kind in KINDS:
        for brand in BRANDS:
            status, rows = api.request_report(brand, kind)
            if status != "COMPLETED":
                cache["last_error"] = f"{brand} {kind}: {status}"
                continue  # <- the brand is simply not written. Nothing else notices.
            cache["data"][kind][brand] = {"rows": rows, "from": day}
    return cache


def guarded_nightly(api: FakeAdsApi, day: str, previous: dict | None = None, max_retries: int = 3) -> dict:
    """Same job with the four guards."""
    cache = {"day": day, "data": {k: {} for k in KINDS}, "last_error": None, "outcomes": {}}
    for kind in KINDS:
        for brand in BRANDS:
            status, rows, retries, reasked = "", [], 0, False
            while True:
                status, rows = api.request_report(brand, kind)
                if status in RETRYABLE and retries < max_retries:   # guard 1: retry
                    retries += 1
                    continue
                if status in GAVE_UP and not reasked:               # guard 2: re-ask once
                    reasked = True
                    continue
                break
            if status == "COMPLETED":
                cache["data"][kind][brand] = {"rows": rows, "from": day}
                outcome = "ok"
            else:
                old = (previous or {}).get("data", {}).get(kind, {}).get(brand)
                if old:                                              # guard 3: keep last good
                    cache["data"][kind][brand] = old
                    outcome = f"kept data from {old['from']} ({status})"
                else:
                    outcome = f"no data ({status})"
                cache["last_error"] = f"{brand} {kind}: {status}"
            cache["outcomes"][(brand, kind)] = outcome               # guard 4: record it
    return cache


def find_gaps(cache: dict) -> list[str]:
    """The check I ran by hand: is every brand in every cache, and is it fresh?"""
    gaps = []
    for kind in KINDS:
        for brand in BRANDS:
            entry = cache["data"][kind].get(brand)
            if entry is None:
                gaps.append(f"{kind}: {brand} is MISSING")
            elif entry["from"] != cache["day"]:
                gaps.append(f"{kind}: {brand} is stale (from {entry['from']})")
    return gaps


def describe(cache: dict) -> str:
    lines = []
    for kind in KINDS:
        cells = []
        for brand in BRANDS:
            entry = cache["data"][kind].get(brand)
            if entry is None:
                cells.append(f"{brand}: MISSING")
            else:
                spend = sum(r["spend"] for r in entry["rows"])
                stale = "" if entry["from"] == cache["day"] else f" (from {entry['from']})"
                cells.append(f"{brand}: {len(entry['rows'])} rows, ${spend:,.0f}{stale}")
        lines.append(f"{kind:<10} | " + " | ".join(cells))
    lines.append(f"LAST ERROR  {cache['last_error'] or 'none'}")
    return "\n".join(lines)


def bad_night() -> dict[tuple[str, str], list[str]]:
    """Every report for one brand fails twice in a row."""
    return {("Indigo Loom", kind): ["FAILED", "FAILED"] for kind in KINDS}


if __name__ == "__main__":
    yesterday = guarded_nightly(FakeAdsApi(), "2026-01-01")

    print("Naive job on a bad night")
    naive = naive_nightly(FakeAdsApi(bad_night()), "2026-01-02")
    print(describe(naive))
    print("Gaps:", len(find_gaps(naive)), "- and the app would just show one brand, with no warning.\n")

    print("Guarded job on the same bad night")
    guarded = guarded_nightly(FakeAdsApi(bad_night()), "2026-01-02", previous=yesterday)
    print(describe(guarded))
    for gap in find_gaps(guarded):
        print("  !", gap)
    print("\nWhat the guarded job wrote down for Indigo Loom:")
    for (brand, kind), outcome in guarded["outcomes"].items():
        if brand == "Indigo Loom":
            print(f"  {kind:<10} {outcome}")
