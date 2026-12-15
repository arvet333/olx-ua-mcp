import pytest

from olxscraper.backends.html import HtmlBackend, _decode_slug_id
from olxscraper.config import Config

CATEGORY_COUNT = 16


@pytest.fixture
def backend():
    return HtmlBackend(Config())


def test_categories_from_home_fixture(backend, fixtures_dir):
    cats = __import__("asyncio").run(
        backend.categories(html=(fixtures_dir / "html_home.html").read_text(encoding="utf-8")))
    assert len(cats) >= CATEGORY_COUNT
    by_id = {c.id: c for c in cats}
    assert 36 in by_id and by_id[36].name == "Дитячий світ"
    assert all(c.name and c.name != "N/A" and c.id > 0 for c in cats)
    assert len({c.id for c in cats}) == len(cats), "no duplicate ids (promo links leak)"
    assert all("utm_" not in (c.slug or "") for c in cats)


def test_listing_cards_from_category_fixture(backend, fixtures_dir):
    html = (fixtures_dir / "html_listing.html").read_text(encoding="utf-8")
    ads = backend.parse_cards(html, max_ads=20)
    assert ads, "expected cards in saved listing page"
    assert all(a.title and a.price.label for a in ads)
    assert any(a.url.startswith("http") for a in ads)


def test_ad_detail_fixture_full_parse(backend, fixtures_dir):
    ad = backend.parse_ad((fixtures_dir / "html_ad_detail.html").read_text(encoding="utf-8"))
    assert ad.id == 941340660
    assert ad.title and "iPhone" in ad.title
    assert len(ad.description) > 50
    assert len(ad.photos) >= 5


def test_slug_id_not_decodable_returns_zero():
    assert _decode_slug_id("https://olx.ua/x-ID11HLHS.html") == 0
    assert _decode_slug_id("https://olx.ua/x-ID941340660.html") == 941340660
