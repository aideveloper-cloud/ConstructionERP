"""Employee-ID-only login (KGF-Construction, Thai edition default).

With ``login_employee_code_only`` on, staff sign in with their employee ID and
nothing else: an email in the login form finds no account (the same 401 as a
wrong ID), self-registration is closed with no bootstrap exception, and an
admin cannot create an account without an employee ID. The seeded demo
accounts carry employee IDs, which take the same password-free demo path as
the login page tiles. The suite runs with the switch off (conftest), so each
test here turns it on.
"""

from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from fastapi import HTTPException

from tests._pg import transactional_session

PASSWORD = "SitePass2026x"


@pytest.fixture
def code_only(monkeypatch):
    from app.config import get_settings

    monkeypatch.setenv("LOGIN_EMPLOYEE_CODE_ONLY", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest_asyncio.fixture
async def session(code_only):
    from app.modules.users.models import User
    from app.modules.users.service import hash_password

    async with transactional_session() as s:
        s.add(
            User(
                id=uuid.uuid4(),
                email="somchai@example.com",
                employee_code="EMP001",
                hashed_password=hash_password(PASSWORD),
                full_name="Somchai",
                role="editor",
                locale="th",
                is_active=True,
                metadata_={},
            )
        )
        await s.commit()
        yield s


def _service(session):
    from app.config import get_settings
    from app.modules.users.service import UserService

    return UserService(session, get_settings())


@pytest.mark.asyncio
async def test_staff_sign_in_with_their_employee_id(session):
    from app.modules.users.schemas import LoginRequest

    tokens = await _service(session).login(LoginRequest(email="emp001", password=PASSWORD))
    assert tokens.access_token


@pytest.mark.asyncio
async def test_an_email_is_refused_like_a_wrong_id(session):
    from app.modules.users.schemas import LoginRequest

    with pytest.raises(HTTPException) as by_email:
        await _service(session).login(LoginRequest(email="somchai@example.com", password=PASSWORD))
    with pytest.raises(HTTPException) as wrong_id:
        await _service(session).login(LoginRequest(email="EMP999", password=PASSWORD))
    assert by_email.value.status_code == wrong_id.value.status_code == 401
    assert by_email.value.detail == wrong_id.value.detail


@pytest.mark.asyncio
async def test_self_registration_is_closed_even_on_a_fresh_install(code_only):
    from app.modules.users.schemas import UserCreate

    async with transactional_session() as s:
        with pytest.raises(HTTPException) as exc:
            await _service(s).register(UserCreate(email="first@example.com", password=PASSWORD, full_name="First"))
    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_an_admin_created_account_needs_an_employee_id(session):
    from app.modules.users.schemas import AdminUserCreate

    with pytest.raises(HTTPException) as exc:
        await _service(session).admin_create(
            AdminUserCreate(email="new@example.com", password=PASSWORD, full_name="New")
        )
    assert exc.value.status_code == 422

    user = await _service(session).admin_create(
        AdminUserCreate(employee_code="emp002", password=PASSWORD, full_name="Somsri")
    )
    assert user.employee_code == "EMP002"


@pytest.mark.asyncio
async def test_a_demo_employee_id_takes_the_demo_path(session, monkeypatch):
    import app.core.demo_login
    from app.modules.users.schemas import LoginRequest
    from app.modules.users.service import UserService

    monkeypatch.setenv("SEED_DEMO", "true")
    monkeypatch.setattr(app.core.demo_login, "demo_login_enabled", lambda *_a, **_k: True)
    seen: list[str] = []

    async def fake_demo_login(self, email):
        seen.append(email)
        return "demo-tokens"

    monkeypatch.setattr(UserService, "demo_login", fake_demo_login)

    assert await _service(session).login(LoginRequest(email="mgr001", password="anything")) == "demo-tokens"
    assert seen == ["manager@openconstructionerp.com"]
    # The demo email no longer works once logins are employee ID only.
    with pytest.raises(HTTPException):
        await _service(session).login(LoginRequest(email="manager@openconstructionerp.com", password="x"))


def test_every_demo_employee_id_belongs_to_a_demo_account():
    from app.core.demo_accounts import DEMO_ACCOUNT_EMAILS, DEMO_EMPLOYEE_CODES
    from app.modules.users.schemas import validate_employee_code

    assert set(DEMO_EMPLOYEE_CODES.values()) == DEMO_ACCOUNT_EMAILS
    for code in DEMO_EMPLOYEE_CODES:
        assert validate_employee_code(code) == code


@pytest.mark.asyncio
async def test_create_admin_makes_an_admin_who_signs_in_by_employee_id(session):
    from app.cli import _create_admin, _promote_user_to_admin
    from app.modules.users.schemas import LoginRequest

    message = await _create_admin(session, "own001", "Owner", PASSWORD)
    assert "OWN001" in message
    tokens = await _service(session).login(LoginRequest(email="OWN001", password=PASSWORD))
    assert tokens.access_token

    with pytest.raises(LookupError):
        await _create_admin(session, "OWN001", "Someone else", PASSWORD)
    with pytest.raises(ValueError):
        await _create_admin(session, "own002", "Weak", "short")

    # promote-admin finds an account by its employee ID too.
    assert "now an active admin" in await _promote_user_to_admin(session, "emp001")
