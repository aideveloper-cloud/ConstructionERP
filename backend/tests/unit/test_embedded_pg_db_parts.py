"""Database parts mean "use my own database", for the CLI too.

docker-compose.prod.yml hands the database over as parts (OE_DB_HOST,
OE_DB_PASSWORD, ...) and the settings assemble the URL from them. The container
entrypoint already reads that as an external database, but
``embedded_pg.is_requested`` only looked at DATABASE_URL, so a CLI command run
inside such a container (create-admin, promote-admin) booted an empty embedded
cluster and failed on a missing users table.
"""

from __future__ import annotations

import pytest

from app.core import embedded_pg


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    for name in ("OE_USE_EMBEDDED_PG", "DATABASE_URL", "OE_DB_PASSWORD"):
        monkeypatch.delenv(name, raising=False)


def test_embedded_is_the_default():
    assert embedded_pg.is_requested() is True


def test_database_parts_opt_out_of_embedded(monkeypatch):
    monkeypatch.setenv("OE_DB_PASSWORD", "secret")
    assert embedded_pg.is_requested() is False


def test_an_explicit_embedded_flag_still_wins(monkeypatch):
    monkeypatch.setenv("OE_DB_PASSWORD", "secret")
    monkeypatch.setenv("OE_USE_EMBEDDED_PG", "1")
    assert embedded_pg.is_requested() is True
