"""Backend protocol. REST is primary; HTML is the resilience fallback."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from ..models import AdFull, Category, SearchFilters


class OlxError(Exception):
    """Base for client-side failures."""


class BlockedError(OlxError):
    """OLX refused the request. status=403 => do NOT retry (extends the ban);
    status=429 => transient, retry with backoff."""
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class NotFoundError(OlxError):
    """Ad does not exist / was removed."""


@runtime_checkable
class SearchBackend(Protocol):
    async def search(self, filters: SearchFilters, max_ads: int) -> list[AdFull]: ...
    async def get_ad(self, ad_id: int) -> AdFull: ...
    async def categories(self) -> list[Category]: ...
