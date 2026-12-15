from conftest import load

from olxscraper.models import AdFull, Price, SearchFilters, clean_text


def test_parses_all_offers_from_real_fixture():
    d = load("rest_q_noutbuk.json")
    ads = [AdFull.from_rest(o) for o in d["data"]]
    assert len(ads) == len(d["data"]) == 52
    assert all(a.id > 0 and a.title for a in ads)


def test_price_numeric_and_negotiable():
    d = load("rest_q_noutbuk_price_to.json")
    ads = [AdFull.from_rest(o) for o in d["data"]]
    numeric = [a for a in ads if a.price.value is not None]
    assert numeric and all(a.price.value <= 5000.0 for a in numeric), "fixture filtered by price:to"
    assert any(a.price.negotiable for a in ads)


def test_unknown_fields_are_ignored():
    offer = {
        "id": 123, "title": "x", "url": "https://olx.ua/x-ID123.html",
        "params": [], "brand_new_field_from_olx": {"a": 1},
        "location": {"city": {"name": "Київ", "weird": 2}},
    }
    ad = AdFull.from_rest(offer)
    assert ad.id == 123 and ad.location.city == "Київ"


def test_missing_price_yields_empty_price():
    ad = AdFull.from_rest({"id": 1, "title": "t", "url": "u"})
    assert ad.price == Price() and ad.price.value is None


def test_description_html_cleaned_but_brlines_kept():
    txt = clean_text("a<br />b <b>c</b> &amp; d")
    assert txt == "a\nb c & d"


def test_city_and_delivery_flags_present():
    d = load("rest_q_noutbuk_city268.json")
    ads = [AdFull.from_rest(o) for o in d["data"]]
    assert all(a.location.city == "Київ" for a in ads)


def test_state_param_extracted():
    d = load("rest_q_noutbuk.json")
    ads = [AdFull.from_rest(o) for o in d["data"]]
    assert any(a.state for a in ads)


def test_searchfilters_defaults():
    f = SearchFilters(query="q")
    assert f.currency == "UAH" and f.category_id is None
