"""K Garden through Keycloak: provider addresses for the browser vs this server, and the setup warning."""

from __future__ import annotations

import pytest

from app.modules.users import kgarden_access as kg
from app.modules.users import router


class _S:
    oidc_issuer_url = "http://kc.localhost:8020/realms/kgarden"
    oidc_internal_issuer_url = "http://host.lima.internal:8025/realms/kgarden"


@pytest.fixture
def settings(monkeypatch):
    s = _S()
    monkeypatch.setattr("app.config.get_settings", lambda: s)
    return s


def test_server_calls_go_to_the_internal_address(settings):
    url = "http://kc.localhost:8020/realms/kgarden/protocol/openid-connect/token"
    assert router._oidc_url(url, for_server=True) == "http://host.lima.internal:8025/realms/kgarden/protocol/openid-connect/token"


def test_browser_addresses_go_to_the_public_issuer(settings):
    url = "http://host.lima.internal:8025/realms/kgarden/protocol/openid-connect/auth"
    assert router._oidc_url(url, for_server=False) == "http://kc.localhost:8020/realms/kgarden/protocol/openid-connect/auth"
    public = "http://kc.localhost:8020/realms/kgarden/protocol/openid-connect/logout"
    assert router._oidc_url(public, for_server=False) == public


def test_no_internal_address_changes_nothing(settings):
    settings.oidc_internal_issuer_url = ""
    url = "http://kc.localhost:8020/realms/kgarden/protocol/openid-connect/token"
    assert router._oidc_url(url, for_server=True) == url


def test_keycloak_mode_needs_no_erpnext_poller_key(monkeypatch):
    monkeypatch.setenv("KGARDEN_ACCESS_ENABLED", "true")
    monkeypatch.delenv("KGARDEN_ACCESS_API_KEY", raising=False)
    assert kg.setup_problem(True, {}, keycloak=True) is None
    assert "KGARDEN_ACCESS_API_KEY" in (kg.setup_problem(True, {}) or "")
