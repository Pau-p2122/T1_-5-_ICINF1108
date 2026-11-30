import pytest


def _seed_cards(client, admin_headers, count=3):
    for i in range(count):
        res = client.post(
            "/api/v1/cards/",
            json={
                "name": f"Carta {i}",
                "expansion": "Jungle" if i < 2 else "Fossil",
                "rarity": "Rare",
                "card_number": str(i),
            },
            headers=admin_headers,
        )
        assert res.status_code == 201


def test_response_has_full_pagination_contract(client, admin_headers):
    _seed_cards(client, admin_headers)
    body = client.get("/api/v1/cards/").json()
    assert set(body) == {"total", "limit", "offset", "items"}
    assert body["limit"] == 10
    assert body["offset"] == 0


def test_total_counts_all_records_not_only_the_page(client, admin_headers):
    _seed_cards(client, admin_headers, 3)
    body = client.get("/api/v1/cards/?limit=2").json()
    assert body["total"] == 3
    assert body["limit"] == 2
    assert len(body["items"]) == 2


def test_skip_is_reported_as_offset(client, admin_headers):
    _seed_cards(client, admin_headers, 3)
    body = client.get("/api/v1/cards/?limit=2&skip=2").json()
    assert body["offset"] == 2
    assert body["total"] == 3
    assert len(body["items"]) == 1


def test_skip_beyond_total_returns_empty_page(client, admin_headers):
    _seed_cards(client, admin_headers, 3)
    body = client.get("/api/v1/cards/?skip=50").json()
    assert body["items"] == []
    assert body["total"] == 3


def test_total_reflects_filters(client, admin_headers):
    _seed_cards(client, admin_headers, 3)
    body = client.get("/api/v1/cards/?expansion=Jungle").json()
    assert body["total"] == 2
    assert len(body["items"]) == 2


def test_sorting_descending_by_name(client, admin_headers):
    _seed_cards(client, admin_headers, 3)
    names = [
        c["name"]
        for c in client.get("/api/v1/cards/?sort_by=name&sort_order=desc").json()[
            "items"
        ]
    ]
    assert names == sorted(names, reverse=True)


@pytest.mark.parametrize(
    "query",
    ["limit=0", "limit=101", "skip=-1", "sort_order=sideways"],
)
def test_invalid_pagination_params_return_422(client, query):
    res = client.get(f"/api/v1/cards/?{query}")
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"
