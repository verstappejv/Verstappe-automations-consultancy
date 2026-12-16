"""Gedeelde testopzet: scripts vindbaar maken en internet blokkeren."""

import socket
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / '_tools' / 'marktinzicht'), str(ROOT / '_tools')]


@pytest.fixture(autouse=True)
def geen_internet(monkeypatch):
    """Een test die toch internet zoekt, faalt meteen."""

    def geweigerd(*args, **kwargs):
        raise RuntimeError('Tests mogen geen internet gebruiken; gebruik een nepantwoord.')

    monkeypatch.setattr(socket.socket, 'connect', geweigerd)
    monkeypatch.setattr(socket, 'getaddrinfo', geweigerd)
