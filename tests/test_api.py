import re
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_get_address_data_contract():
    response = client.get("/api/address-data")
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data["version"], str) and data["version"].strip() != ""
    records = data["records"]
    assert isinstance(records, list)
    assert len(records) == 6

    zip_set = set()
    pair_set = set()
    for item in records:
        assert re.fullmatch(r"[0-9]{3}", item["zipCode"])
        assert isinstance(item["city"], str) and item["city"].strip() != ""
        assert isinstance(item["district"], str) and item["district"].strip() != ""
        zip_set.add(item["zipCode"])
        pair_set.add((item["city"], item["district"]))

    assert len(zip_set) == 6
    assert len(pair_set) == 6


def test_index_html_served():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]