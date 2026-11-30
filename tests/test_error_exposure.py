def test_validation_error_does_not_echo_short_password(client):
    secret = "corta123"
    res = client.post(
        "/api/v1/auth/register", json={"email": "a@test.com", "password": secret}
    )
    assert res.status_code == 422
    assert secret not in res.text
    details = res.json()["error"]["details"]
    assert any("password" in d["loc"] for d in details)
    for d in details:
        assert "input" not in d
        assert "ctx" not in d


def test_validation_error_does_not_echo_password_with_invalid_email(client):
    secret = "una-clave-larga-123"
    res = client.post(
        "/api/v1/auth/register", json={"email": "no-es-un-correo", "password": secret}
    )
    assert res.status_code == 422
    assert secret not in res.text


def test_reset_password_validation_does_not_echo_new_password(client):
    secret = "Short1"
    res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": "tokenfalso12345", "new_password": secret},
    )
    assert res.status_code == 422
    assert secret not in res.text
    assert "tokenfalso12345" not in res.text


def test_reset_password_with_bad_token_does_not_echo_token_or_password(client):
    token, password = "tokenfalso12345", "ValidNewPass123"
    res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": password},
    )
    assert res.status_code == 400
    assert token not in res.text
    assert password not in res.text


def test_failed_login_does_not_echo_password(client):
    password = "una-clave-larga-123"
    client.post(
        "/api/v1/auth/register", json={"email": "eco@test.com", "password": password}
    )
    wrong = "clave-equivocada-123"
    res = client.post(
        "/api/v1/auth/login", json={"email": "eco@test.com", "password": wrong}
    )
    assert res.status_code == 401
    assert wrong not in res.text
    assert password not in res.text


def test_invalid_bearer_token_is_not_echoed(client):
    bogus = "token-inventado-que-no-debe-aparecer"
    res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {bogus}"})
    assert res.status_code == 401
    assert bogus not in res.text
