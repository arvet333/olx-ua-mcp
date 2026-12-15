from olxscraper.models import AdFull
from olxscraper.store import Store


def _ad(id_, title="t", price=100.0):
    return AdFull(id=id_, title=title, url=f"https://olx.ua/x-ID{id_}.html")


def test_upsert_first_insert_is_new():
    s = Store(":memory:")
    new = s.upsert_ads([_ad(1), _ad(2)])
    assert [a.id for a in new] == [1, 2]


def test_upsert_second_time_not_new_and_updates():
    s = Store(":memory:")
    s.upsert_ads([_ad(1)])
    a2 = _ad(1, title="updated")
    new = s.upsert_ads([a2])
    assert new == []
    row = s.db.execute("SELECT title FROM ads WHERE id=1").fetchone()
    assert row["title"] == "updated"


def test_watches_crud_and_touch():
    s = Store(":memory:")
    s.add_watch("gpu", {"query": "rtx"}, 30)
    w = s.get_watch("gpu")
    assert w["max_ads"] == 30 and w["last_check"] is None
    s.touch_watch("gpu")
    assert s.get_watch("gpu")["last_check"] is not None
    assert len(s.list_watches()) == 1
    s.add_watch("gpu", {"query": "rtx 3060"})
    assert "3060" in s.get_watch("gpu")["filters_json"]
