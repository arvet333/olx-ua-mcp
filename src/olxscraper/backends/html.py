"""HTML backend: resilience fallback and category catalog.

Selectors verified live 2026-12; the listing/detail parsing approach was informed by
analysis of Kittyskj/OLX-PASC (MIT). Only data-testid/data-cy hooks are used —
hashed emotion CSS classes are deliberately avoided as they churn constantly.
"""
from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..config import Config
from ..models import AdFull, AdSummary, Category, Location, Price, SearchFilters
from .base import BlockedError, OlxError

_ID_URL_RE = re.compile(r"-ID(\w+)\.html")


class HtmlBackend:
    def __init__(self, cfg: Config, client=None):
        self.cfg = cfg
        self._client = client  # httpx.AsyncClient injected (tests reuse mocks)

    async def _get_html(self, url: str) -> str:
        if self._client is None:
            import httpx
            self._client = httpx.AsyncClient(timeout=self.cfg.timeout_s, follow_redirects=True)
        resp = await self._client.get(url, headers={"User-Agent": self.cfg.user_agent})
        if resp.status_code in (401, 403, 429):
            raise BlockedError(f"HTTP {resp.status_code} from {url}")
        resp.raise_for_status()
        return resp.text

    async def categories(self, html: str | None = None) -> list[Category]:
        html = html if html is not None else await self._get_html(self.cfg.base_url + "/uk/")
        soup = BeautifulSoup(html, "html.parser")
        div = soup.find("div", {"data-testid": "home-categories-menu-row"})
        cats: list[Category] = []
        if not div:
            raise OlxError("category menu not found in home page HTML")
        for link in div.find_all("a"):
            name_el = link.find("p", {"data-nx-name": True}) or link.find("p")
            slug = link.get("data-path") or ""
            cid = re.sub(r"\D", "", link.get("data-cy") or link.get("data-testid") or "")
            href = link.get("href") or ""
            # skip promo/external links (business.olx.ua etc.) and entries without a numeric id
            if not (name_el and cid.isdigit() and int(cid) > 0 and href.startswith("/")):
                continue
            cats.append(Category(id=int(cid), name=name_el.get_text(strip=True), slug=slug or None))
        return cats

    def _search_url(self, filters: SearchFilters) -> str:
        from urllib.parse import quote
        if filters.query:
            return f"{self.cfg.base_url}/uk/search/?search%5Bquery%5D={quote(filters.query)}"
        if filters.category_id:
            # best effort: category slug unknown here; OLX accepts numeric via id path is unreliable —
            # the HTML fallback is intended for queries, not deep category browse.
            return f"{self.cfg.base_url}/uk/search/?search%5Bcategory_id%5D={filters.category_id}"
        return self.cfg.base_url + "/uk/"

    async def search(self, filters: SearchFilters, max_ads: int) -> list[AdSummary]:  # type: ignore[override]
        return self.parse_cards(await self._get_html(self._search_url(filters)), max_ads)

    def parse_cards(self, html: str, max_ads: int = 10_000) -> list[AdSummary]:
        soup = BeautifulSoup(html, "html.parser")
        out: list[AdSummary] = []
        for block in soup.find_all("div", {"data-testid": "l-card"}):
            title_el = block.find("div", {"data-testid": "ad-card-title"})
            h = title_el.find(["h4", "h5", "h6", "h1", "h2", "h3"]) if title_el else None
            link = block.find("a", {"data-testid": "card-title-link"}) or block.find("a", href=True)
            href = (link or {}).get("href") or ""
            url = href if href.startswith("http") else self.cfg.base_url + href
            m = _ID_URL_RE.search(url)
            price_el = block.find("p", {"data-testid": "ad-price"})
            loc_el = block.find("p", {"data-testid": "location-date"})
            img = block.find("img")
            if not (m and title_el):
                continue
            out.append(AdSummary(
                id=int(m.group(1)) if m.group(1).isdigit() else _decode_slug_id(url),
                title=h.get_text(strip=True) if h else title_el.get_text(strip=True),
                url=url,
                price=Price(label=price_el.get_text(strip=True) if price_el else None),
                location=Location(city=(loc_el.get_text(strip=True) if loc_el else None)),
                delivery=block.find("div", {"data-testid": "card-delivery-badge"}) is not None,
                photo=(img or {}).get("src"),
            ))
            if len(out) >= max_ads:
                break
        return out  # type: ignore[return-value]

    async def get_ad_by_url(self, url: str) -> AdFull:
        return self.parse_ad(await self._get_html(url))

    async def get_ad(self, ad_id: int) -> AdFull:
        return await self.get_ad_by_url(f"{self.cfg.base_url}/d/uk/obyavlenie/x-ID{ad_id}.html")

    def parse_ad(self, html: str) -> AdFull:
        soup = BeautifulSoup(html, "html.parser")
        desc = soup.find("div", {"data-testid": "ad_description"})
        title = soup.find(attrs={"data-testid": "offer_title"}) or soup.find("h1")
        params: dict[str, str] = {}
        for p_el in (soup.find("div", {"data-testid": "ad-parameters-container"}) or soup).find_all("p"):
            txt = p_el.get_text(strip=True)
            if ":" in txt and len(txt) < 120:
                k, v = txt.split(":", 1)
                params[k.strip()] = v.strip()
        imgs: list[str] = []
        for slide in soup.find_all(attrs={"data-cy": "adPhotos-swiperSlide"}):
            for img in slide.find_all("img"):
                src = img.get("src")
                if src and src not in imgs:
                    imgs.append(src)
        price_el = soup.find("h4", {"data-testid": "ad-price"}) or soup.find(
            "p", {"data-testid": "ad-price"})
        return AdFull(
            id=_extract_ad_id(html, soup) or 0,
            title=title.get_text(strip=True) if title else "",
            url="",
            price=Price(label=price_el.get_text(strip=True) if price_el else None),
            description=desc.get_text(separator=" ", strip=True) if desc else "",
            photos=imgs,
            photo=imgs[0] if imgs else None,
            params={k: v for k, v in params.items() if k not in ("ID",)},
        )


def _decode_slug_id(url: str) -> int:
    """URL slug (e.g. ID11HLHS) is NOT numerically decodable — return 0.
    The real numeric id is recovered from the ad page footer by parse_ad()."""
    m = _ID_URL_RE.search(url)
    if m and m.group(1).isdigit():
        return int(m.group(1))
    return 0


def _extract_ad_id(html: str, soup) -> int | None:
    footer = soup.find("div", {"data-cy": "ad-footer-bar-section"})
    if footer:
        m = re.search(r"ID[:\s]+(\d+)", footer.get_text(" ", strip=True))
        if m:
            return int(m.group(1))
    m = re.search(r"/(\d{6,})\.html", html)
    return int(m.group(1)) if m else None
