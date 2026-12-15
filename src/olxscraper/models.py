"""Typed models for OLX offers, mapped from the internal /api/v1/offers schema.

Validated against captured fixtures (tests/fixtures/rest_*.json, 2026-12).
Unknown fields are ignored on purpose so OLX-side additions never break parsing.
"""
from __future__ import annotations

import html as html_lib
import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

_TAG_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)
_TAG_ANY_RE = re.compile(r"<[^>]+>")


def clean_text(raw: str | None) -> str:
    if not raw:
        return ""
    text = _TAG_RE.sub("\n", raw)
    text = _TAG_ANY_RE.sub("", text)
    return html_lib.unescape(text).strip()


class Category(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: int
    name: str
    slug: str | None = None
    parent_id: int | None = None


class Price(BaseModel):
    model_config = ConfigDict(extra="ignore")
    value: float | None = None      # numeric amount, None for "Договірна"/"Безоплатно"
    currency: str | None = None
    label: str | None = None        # display string as shown on OLX
    negotiable: bool = False

    @classmethod
    def from_param(cls, param: dict) -> Price:
        v = param.get("value") or {}
        amount = v.get("value")
        return cls(
            value=float(amount) if isinstance(amount, (int, float)) else None,
            currency=v.get("currency"),
            label=v.get("label"),
            negotiable=bool(v.get("negotiable")),
        )


class Location(BaseModel):
    model_config = ConfigDict(extra="ignore")
    city: str | None = None
    district: str | None = None
    region: str | None = None


class Seller(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: int | None = None
    name: str | None = None
    business: bool = False
    # NOTE: phone numbers are intentionally never parsed (privacy; not needed for monitoring).


class AdSummary(BaseModel):
    """Compact form used by search results and MCP outputs (no personal data)."""
    model_config = ConfigDict(extra="ignore")
    id: int
    title: str
    url: str
    price: Price = Field(default_factory=Price)
    location: Location = Field(default_factory=Location)
    state: str | None = None
    created_time: datetime | None = None
    delivery: bool = False
    photo: str | None = None


class AdFull(AdSummary):
    description: str = ""
    photos: list[str] = Field(default_factory=list)
    params: dict[str, str] = Field(default_factory=dict)
    seller: Seller = Field(default_factory=Seller)

    def to_summary(self) -> AdSummary:
        return AdSummary(**{k: v for k, v in self.model_dump().items() if k != "seller"})

    @classmethod
    def from_rest(cls, offer: dict) -> AdFull:
        params: dict[str, str] = {}
        price = Price()
        state: str | None = None
        for p in offer.get("params") or []:
            v = p.get("value") or {}
            label = v.get("label")
            if p.get("key") == "price":
                price = Price.from_param(p)
            elif label:
                params[p.get("key") or p.get("name", "?")] = str(label)
                if p.get("key") == "state":
                    state = str(label)
        loc = offer.get("location") or {}
        user = offer.get("user") or {}
        photos = [ph.get("link", "") for ph in (offer.get("photos") or []) if ph.get("link")]
        created = offer.get("created_time")
        return cls(
            id=int(offer["id"]),
            title=offer.get("title", ""),
            url=offer.get("url", ""),
            price=price,
            state=state,
            location=Location(
                city=(loc.get("city") or {}).get("name"),
                district=(loc.get("district") or {}).get("name"),
                region=(loc.get("region") or {}).get("name"),
            ),
            created_time=datetime.fromisoformat(created) if created else None,
            delivery=bool((offer.get("delivery") or {}).get("rock", {}).get("active"))
                     or bool(offer.get("payAndShip", {}).get("sellerPaidDeliveryEnabled")),
            photos=photos,
            photo=photos[0] if photos else None,
            description=clean_text(offer.get("description")),
            params=params,
            seller=Seller(
                id=user.get("id"),
                name=user.get("name"),
                business=bool(offer.get("business")),
            ),
        )


class SearchFilters(BaseModel):
    """Validated param names confirmed against live API on 2026-12-15:
    query, category_id, city_id, filter_float_price:from/to (no 'search[...]' wrapper —
    the wrapped form is silently ignored by the API)."""
    model_config = ConfigDict(extra="ignore")
    query: str | None = None
    category_id: int | None = None
    city_id: int | None = None
    price_from: float | None = None
    price_to: float | None = None
    sort: str | None = None  # e.g. "relevance:desc", "created_time:desc"
    currency: str = "UAH"
