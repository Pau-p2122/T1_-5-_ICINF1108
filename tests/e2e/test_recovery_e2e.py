import os

import httpx
import pytest

E2E_BASE_URL = os.getenv("E2E_BASE_URL")

pytestmark = pytest.mark.skipif(
    not E2E_BASE_URL,
    reason="Define E2E_BASE_URL (ej. http://127.0.0.1:8000) para ejecutar pruebas E2E por HTTP externo.",
)


def _client() -> httpx.Client:
    return httpx.Client(base_url=E2E_BASE_URL.rstrip("/"), timeout=10.0)


def test_e2e_scenario_1_request_recovery_generic_response():
    email = os.getenv("E2E_TEST_EMAIL", "trainer@tcg.cl")
    with _client() as http:
        res_existing = http.post("/api/v1/auth/forgot-password", json={"email": email})
        assert res_existing.status_code == 200
        body_existing = res_existing.json()
        assert "message" in body_existing
        assert "reset_token" not in body_existing

        res_non_existing = http.post(
            "/api/v1/auth/forgot-password",
            json={"email": "no-existe-e2e@tcg.cl"},
        )
        assert res_non_existing.status_code == 200
        assert res_non_existing.json()["message"] == body_existing["message"]


def test_e2e_scenario_2_successful_reset_and_login():
    token = os.getenv("E2E_RESET_TOKEN")
    if not token:
        pytest.skip("Define E2E_RESET_TOKEN para probar el restablecimiento exitoso y login E2E.")

    email = os.getenv("E2E_TEST_EMAIL", "trainer@tcg.cl")
    new_password = os.getenv("E2E_NEW_PASSWORD", "E2eExternalPass123!")

    with _client() as http:
        reset_res = http.post(
            "/api/v1/auth/reset-password",
            json={"token": token, "new_password": new_password},
        )
        assert reset_res.status_code == 200

        login_res = http.post(
            "/api/v1/auth/login",
            json={"email": email, "password": new_password},
        )
        assert login_res.status_code == 200
        assert "access_token" in login_res.json()


def test_e2e_scenario_3_reject_reused_or_invalid_token():
    new_password = os.getenv("E2E_NEW_PASSWORD", "E2eExternalPass123!")
    reused_token = os.getenv("E2E_USED_TOKEN") or os.getenv("E2E_RESET_TOKEN")

    with _client() as http:
        invalid_res = http.post(
            "/api/v1/auth/reset-password",
            json={"token": "token-invalido-e2e", "new_password": new_password},
        )
        assert invalid_res.status_code in (400, 401)

        if reused_token:
            replay_res = http.post(
                "/api/v1/auth/reset-password",
                json={"token": reused_token, "new_password": "AnotherValidPass123!"},
            )
            assert replay_res.status_code in (400, 409)