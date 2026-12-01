"""A password an admin chose must be replaced by the person's own.

An account an admin creates, and a password IT sets from a reset request, is
flagged; the sign-in token says so for the frontend, the server refuses every
call but the password change (and who-am-I / sign-out), and changing the
password clears it. The create-admin CLI sets up the operator's own account,
so it leaves the flag off unless asked.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
import pytest_asyncio
from fastapi import HTTPException

from tests._pg import transactional_session

TEMP_PASSWORD = "AdminChose2026x"
OWN_PASSWORD = "MyOwnPick2026y"


@pytest_asyncio.fixture
async def session(monkeypatch):
    from app.config import get_settings

    monkeypatch.setenv("LOGIN_EMPLOYEE_CODE_ONLY", "true")
    get_settings.cache_clear()
    async with transactional_session() as s:
        yield s
    get_settings.cache_clear()


def _service(session):
    from app.config import get_settings
    from app.modules.users.service import UserService

    return UserService(session, get_settings())


def _claims(token: str) -> dict:
    from app.config import get_settings
    from app.core.jwt_keys import decode_jwt

    return decode_jwt(token, get_settings())


async def _new_staff(session, code="EMP100"):
    from app.modules.users.schemas import AdminUserCreate

    return await _service(session).admin_create(
        AdminUserCreate(employee_code=code, full_name="Somsri", password=TEMP_PASSWORD, role="editor")
    )


@pytest.mark.asyncio
async def test_an_admin_created_account_must_change_its_password(session):
    from app.modules.users.schemas import ChangePasswordRequest, LoginRequest

    user = await _new_staff(session)
    assert user.must_change_password is True

    tokens = await _service(session).login(LoginRequest(email="EMP100", password=TEMP_PASSWORD))
    assert _claims(tokens.access_token).get("pwd_change") is True

    fresh = await _service(session).change_password(
        user.id, ChangePasswordRequest(current_password=TEMP_PASSWORD, new_password=OWN_PASSWORD)
    )
    assert "pwd_change" not in _claims(fresh.access_token)
    await session.refresh(user)
    assert user.must_change_password is False

    again = await _service(session).login(LoginRequest(email="EMP100", password=OWN_PASSWORD))
    assert "pwd_change" not in _claims(again.access_token)


@pytest.mark.asyncio
async def test_an_admin_reset_signs_out_and_flags_the_account_again(session):
    from app.modules.users.schemas import ChangePasswordRequest, LoginRequest

    user = await _new_staff(session)
    await _service(session).change_password(
        user.id, ChangePasswordRequest(current_password=TEMP_PASSWORD, new_password=OWN_PASSWORD)
    )
    await session.refresh(user)
    assert user.must_change_password is False
    signed_out_before = user.password_changed_at

    reset = await _service(session).admin_reset_password(user.id, "ItReset2026xyz")
    assert reset.must_change_password is True
    assert reset.password_changed_at > signed_out_before
    tokens = await _service(session).login(LoginRequest(email="EMP100", password="ItReset2026xyz"))
    assert _claims(tokens.access_token).get("pwd_change") is True
    with pytest.raises(HTTPException):
        await _service(session).login(LoginRequest(email="EMP100", password=OWN_PASSWORD))


@pytest.mark.asyncio
async def test_a_deactivated_account_is_not_reset(session):
    user = await _new_staff(session)
    user.is_active = False
    await session.flush()
    with pytest.raises(HTTPException) as exc:
        await _service(session).admin_reset_password(user.id, "ItReset2026xyz")
    assert exc.value.status_code == 409


@pytest.mark.asyncio
async def test_the_reset_route_answers_for_an_admin(session):
    """``/{user_id}/reset-password/`` reaches the reset and enforces the rule."""
    from fastapi import FastAPI
    from httpx import ASGITransport, AsyncClient

    from app.dependencies import get_current_user_payload, get_session
    from app.modules.users.router import router
    from app.modules.users.schemas import AdminUserCreate

    user = await _new_staff(session)
    admin = await _service(session).admin_create(
        AdminUserCreate(employee_code="IT900", full_name="IT", password=TEMP_PASSWORD, role="admin")
    )
    # A refused request rolls the session back; keep the two accounts out of it.
    await session.commit()

    async def _session_override():
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise

    async def _payload_override():
        return {"sub": str(admin.id), "role": "admin", "permissions": []}

    app = FastAPI()
    app.include_router(router, prefix="/api/v1/users")
    app.dependency_overrides[get_session] = _session_override
    app.dependency_overrides[get_current_user_payload] = _payload_override

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        weak = await client.post(f"/api/v1/users/{user.id}/reset-password/", json={"new_password": "abc12"})
        assert weak.status_code == 422
        done = await client.post(f"/api/v1/users/{user.id}/reset-password/", json={"new_password": "ItReset2026xyz"})
        assert done.status_code == 200, done.text
        assert done.json()["must_change_password"] is True


@pytest.mark.asyncio
async def test_create_admin_leaves_the_operator_account_alone_unless_asked(session):
    from sqlalchemy import select

    from app.cli import _create_admin
    from app.modules.users.models import User

    await _create_admin(session, "own001", "Owner", TEMP_PASSWORD)
    await _create_admin(session, "own002", "Deputy", TEMP_PASSWORD, must_change_password=True)
    flags = dict((await session.execute(select(User.employee_code, User.must_change_password))).all())
    assert flags["OWN001"] is False
    assert flags["OWN002"] is True


def _request(method: str, path: str):
    return SimpleNamespace(method=method, url=SimpleNamespace(path=path))


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/v1/users/me/"),
        ("GET", "/api/v1/users/me"),
        ("GET", "/api/v1/users/me/preferences/"),
        ("POST", "/api/v1/users/me/change-password/"),
        ("DELETE", "/api/v1/users/me/sessions/abc/"),
    ],
)
def test_the_own_account_and_the_password_change_stay_reachable(method, path):
    from app.dependencies import reject_until_password_changed

    reject_until_password_changed(True, _request(method, path))


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/v1/projects/"),
        ("GET", "/api/v1/users/"),
        ("GET", "/api/v1/users/meeting-notes/"),
        ("PATCH", "/api/v1/users/me/preferences/"),
        ("DELETE", "/api/v1/users/me/"),
    ],
)
def test_everything_else_waits_for_the_new_password(method, path):
    from app.dependencies import reject_until_password_changed

    with pytest.raises(HTTPException) as exc:
        reject_until_password_changed(True, _request(method, path))
    assert exc.value.status_code == 403
    assert exc.value.detail == "password_change_required"
    reject_until_password_changed(False, _request(method, path))


def test_a_new_column_defaults_to_off():
    from app.modules.users.models import User

    column = User.__table__.c.must_change_password
    assert column.nullable is False
    assert str(column.server_default.arg) == "0"
