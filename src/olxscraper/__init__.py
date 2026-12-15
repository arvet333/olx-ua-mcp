"""olxscraper: OLX.ua offers client (library, CLI, MCP server)."""
from .config import Config
from .models import AdFull, AdSummary, Category, SearchFilters
from .service import OlxService

__all__ = ["AdFull", "AdSummary", "Category", "Config", "OlxService", "SearchFilters"]
__version__ = "0.1.0"
