import json
from pathlib import Path

import httpx
import pytest

FIXTURES = Path(__file__).parent / "fixtures"


def load(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture
def fixtures_dir():
    return FIXTURES


def make_client(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


class FakeClock:
    def __init__(self, t: float = 0.0):
        self.t = t

    def __call__(self) -> float:
        return self.t

    def advance(self, dt: float) -> None:
        self.t += dt


def make_sleep(clock: FakeClock):
    async def _sleep(dt: float) -> None:
        clock.advance(dt)
    return _sleep


class RecordingSleep:
    def __init__(self):
        self.calls: list[float] = []

    async def __call__(self, dt: float) -> None:
        self.calls.append(dt)
