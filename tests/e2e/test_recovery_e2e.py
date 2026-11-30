import os
import re
import time
import uuid

import httpx
import pytest

BASE_URL = os.getenv("E2E_BASE_URL")
MAIL_URL = os.getenv("E2E_MAIL_URL")
pytestmark = pytest.mark.skipif(not BASE_URL, reason="Define E2E_BASE_URL")
PASSWORD = "E2eOriginalPass123!"
NEW_PASSWORD = "E2eNewPass456!"
AUTH = "/api/v1/auth"
CARDS = "/api/v1/cards/"
INVENTORY = "/api/v1/inventory/"


def client():
    return httpx.Client(base_url=BASE_URL, timeout=15)


def register(http):
    email = f"e2e-{uuid.uuid4().hex}@tcg.cl"
    response = http.post(
        f"{AUTH}/register", json={"email": email, "password": PASSWORD}
    )
    assert response.status_code == 201, response.text
    return email


def login(http, email, password=PASSWORD):
    response = http.post(f"{AUTH}/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.status_code
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def admin_login(http):
    return login(http, os.environ["E2E_ADMIN_EMAIL"], os.environ["E2E_ADMIN_PASSWORD"])


def card_payload():
    return {
        "name": f"E2E {uuid.uuid4().hex}",
        "expansion": "E2E Set",
        "rarity": "Rare",
        "card_number": "1/10",
    }


def replay_refresh(http, refresh, csrf):
    response = http.post(
        f"{AUTH}/refresh",
        headers={
            "Cookie": f"refresh_token={refresh}; csrf_token={csrf}",
            "X-CSRF-Token": csrf,
        },
    )
    assert response.status_code == 401, response.status_code


def test_e2e_login_business_logout():
    with client() as http, client() as admin, client() as replay:
        email = register(http)
        headers = login(http, email)
        assert http.get(f"{AUTH}/me", headers=headers).status_code == 200
        created = admin.post(CARDS, json=card_payload(), headers=admin_login(admin))
        assert created.status_code == 201, created.text
        card_id = created.json()["id"]
        added = http.post(
            INVENTORY,
            json={"card_id": card_id, "condition": "MINT", "is_for_trade": True},
            headers=headers,
        )
        assert added.status_code == 201, added.text
        inventory = http.get(f"{INVENTORY}me", headers=headers)
        assert inventory.status_code == 200
        assert any(item["card_id"] == card_id for item in inventory.json()["items"])
        refresh = http.cookies["refresh_token"]
        csrf = http.cookies["csrf_token"]
        assert (
            http.post(f"{AUTH}/logout", headers={"X-CSRF-Token": csrf}).status_code
            == 204
        )
        replay_refresh(replay, refresh, csrf)


def recovery_token(email):
    assert MAIL_URL, "Define E2E_MAIL_URL for SMTP recovery testing"
    with httpx.Client(base_url=MAIL_URL, timeout=5) as mail:
        for _ in range(20):
            response = mail.get("/api/v1/messages")
            response.raise_for_status()
            for message in response.json()["messages"]:
                if not any(to["Address"] == email for to in message["To"]):
                    continue
                body = mail.get(f"/view/{message['ID']}.txt")
                body.raise_for_status()
                match = re.search(
                    r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", body.text
                )
                assert match, "Recovery email does not contain a JWT"
                return match.group(0)
            time.sleep(1)
    pytest.fail("Recovery email did not arrive")


def test_e2e_recovery_email_and_revoke_sessions():
    with client() as http, client() as old_session, client() as replay:
        email = register(http)
        old_access = login(old_session, email)
        old_refresh = old_session.cookies["refresh_token"]
        old_csrf = old_session.cookies["csrf_token"]
        requested = http.post(f"{AUTH}/forgot-password", json={"email": email})
        unknown = http.post(
            f"{AUTH}/forgot-password", json={"email": "unknown-e2e@tcg.cl"}
        )
        assert requested.status_code == unknown.status_code == 200
        assert requested.json() == unknown.json()
        assert "reset_token" not in requested.json()
        token = recovery_token(email)
        payload = {"token": token, "new_password": NEW_PASSWORD}
        reset = http.post(f"{AUTH}/reset-password", json=payload)
        assert reset.status_code == 200, reset.status_code
        reused = http.post(f"{AUTH}/reset-password", json=payload)
        assert reused.status_code == 400, reused.status_code
        assert old_session.get(f"{AUTH}/me", headers=old_access).status_code == 401
        replay_refresh(replay, old_refresh, old_csrf)
        denied = http.post(f"{AUTH}/login", json={"email": email, "password": PASSWORD})
        assert denied.status_code == 401
        new_access = login(http, email, NEW_PASSWORD)
        assert http.get(f"{AUTH}/me", headers=new_access).status_code == 200


def test_e2e_permissions():
    with client() as http, client() as admin:
        payload = card_payload()
        assert http.post(CARDS, json=payload).status_code == 401
        email = register(http)
        headers = login(http, email)
        assert http.post(CARDS, json=payload, headers=headers).status_code == 403
        created = admin.post(CARDS, json=payload, headers=admin_login(admin))
        assert created.status_code == 201, created.text
        card_id = created.json()["id"]
        assert http.get(f"{CARDS}{card_id}").status_code == 200
