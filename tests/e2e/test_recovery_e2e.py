import os
import httpx
import pytest

E2E_BASE_URL = os.getenv("E2E_BASE_URL")


@pytest.mark.skipif(
    not E2E_BASE_URL,
    reason="Define E2E_BASE_URL (ej. http://127.0.0.1:8000) para ejecutar pruebas E2E por HTTP externo.",
)
def test_e2e_external_http_forgot_and_reset_password_flow():
    base_url = E2E_BASE_URL.rstrip("/")
    email = os.getenv("E2E_TEST_EMAIL", "trainer@tcg.cl")
    new_password = os.getenv("E2E_NEW_PASSWORD", "E2eExternalPass123!")
    reset_token = os.getenv("E2E_RESET_TOKEN")

    with httpx.Client(base_url=base_url, timeout=10.0) as http:
        forgot_res = http.post("/api/v1/auth/forgot-password", json={"email": email})
        assert forgot_res.status_code == 200

        token = reset_token or forgot_res.json().get("reset_token")
        if token:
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

            replay_res = http.post(
                "/api/v1/auth/reset-password",
                json={"token": token, "new_password": "AnotherValidPass123!"},
            )
            assert replay_res.status_code in (400, 409)
        else:
            invalid_res = http.post(
                "/api/v1/auth/reset-password",
                json={"token": "token-invalido", "new_password": new_password},
            )
            assert invalid_res.status_code in (400, 401)