import httpx
from conftest import FIXTURES, load

from olxscraper.config import Config
from olxscraper.models import SearchFilters
from olxscraper.service import OlxService


def svc_with_fixture_api():
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/offers/941340660"):
            return httpx.Response(200, json=load("rest_ad_single.json"))
        if "city_id" in str(request.url):
            return httpx.Response(200, json=load("rest_q_noutbuk_city268.json"))
        return httpx.Response(200, json=load("rest_q_noutbuk.json"))
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return OlxService(Config(), http_client=client, db_path=":memory:")


async def test_search_returns_summaries_and_stores():
    svc = svc_with_fixture_api()
    ads = await svc.search(SearchFilters(query="ноутбук"), 10)
    assert len(ads) == 10
    assert svc.store.db.execute("SELECT COUNT(*) c FROM ads").fetchone()["c"] == 10


async def test_search_cache_prevents_second_http_call():
    calls = {"n": 0}
    def handler(request):
        calls["n"] += 1
        return httpx.Response(200, json=load("rest_q_noutbuk.json"))
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    svc = OlxService(Config(), http_client=client, db_path=":memory:")
    f = SearchFilters(query="x")
    await svc.search(f, 5)
    await svc.search(f, 5)
    assert calls["n"] == 1


async def test_ad_by_numeric_id():
    svc = svc_with_fixture_api()
    ad = await svc.ad("941340660")
    assert ad.id == 941340660 and ad.title


async def test_blocked_rest_falls_back_to_html(monkeypatch):
    def handler(request):  # everything blocked
        return httpx.Response(403)
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    svc = OlxService(Config(), http_client=client, db_path=":memory:")
    html_page = (FIXTURES / "html_listing.html").read_text(encoding="utf-8")
    monkeypatch.setattr(svc.html, "_get_html", lambda url: _coro(html_page))
    ads = await svc.search(SearchFilters(query="монітор"), 8)
    assert len(ads) == 8 and all(a.title for a in ads)


def _coro(value):
    async def _f(): return value
    return _f()


async def test_watch_flow_new_vs_known():
    page1 = load("rest_q_noutbuk.json")
    state = {"n": 0}
    def handler(request):
        state["n"] += 1
        if state["n"] == 1:
            return httpx.Response(200, json=page1)
        d = dict(page1)
        d["data"] = [{**page1["data"][0], "id": 999001}] + page1["data"]
        return httpx.Response(200, json=d)
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    svc = OlxService(Config(), http_client=client, db_path=":memory:")
    await svc.add_watch("w1", SearchFilters(query="x"), 60)
    first = await svc.check_watch("w1")
    assert 999001 in {a.id for a in first} and len(first) == 53
    second = await svc.check_watch("w1")
    assert second == []
