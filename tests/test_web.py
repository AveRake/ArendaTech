## @file test_web.py
#  @brief Интеграционные тесты веб-адаптера
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.0

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
import requests

from web.app import make_server


@pytest.fixture
def server():
    httpd = make_server(0, units_per_model=2)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield httpd
    httpd.shutdown()
    httpd.server_close()
    thread.join(timeout=5)


@pytest.fixture
def base_url(server):
    return f"http://127.0.0.1:{server.server_port}"


def payload(**overrides):
    data = {
        "full_name": "Иванов Иван",
        "role": "student",
        "model_id": 1,
        "start_date": "2026-12-01",
        "days": 3,
    }
    data.update(overrides)
    return data


class TestCatalog:
    def test_index_page(self, base_url):
        response = requests.get(base_url + "/", timeout=5)
        assert response.status_code == 200
        assert "АрендаТех" in response.text

    def test_models(self, base_url):
        response = requests.get(base_url + "/api/models", timeout=5)
        assert response.status_code == 200
        models = response.json()["models"]
        assert len(models) == 3
        assert models[0]["units_total"] == 2
        assert models[0]["units_available"] == 2

    def test_report_endpoint(self, base_url):
        response = requests.get(base_url + "/api/report", timeout=5)
        assert response.status_code == 200
        assert response.json()["requests_total"] == 0

    def test_unknown_path(self, base_url):
        assert requests.get(base_url + "/nope", timeout=5).status_code == 404


class TestCreateRequest:
    def test_student_request(self, base_url):
        response = requests.post(base_url + "/api/requests",
                                 json=payload(), timeout=5)
        assert response.status_code == 201
        data = response.json()
        assert data["days"] == 3
        assert data["subtotal"] == 1500.0
        assert data["discount_amount"] == 150.0
        assert data["total"] == 1350.0
        assert data["status"] == "На рассмотрении"
        assert data["inventory_number"].startswith("INV-01-")

    def test_teacher_request(self, base_url):
        response = requests.post(
            base_url + "/api/requests",
            json=payload(role="teacher", days=5, model_id=2), timeout=5,
        )
        assert response.status_code == 201
        assert response.json()["total"] == 3325.0

    def test_guest_request(self, base_url):
        response = requests.post(
            base_url + "/api/requests", json=payload(role="guest"), timeout=5
        )
        assert response.status_code == 201
        assert response.json()["total"] == 1500.0

    def test_empty_name(self, base_url):
        response = requests.post(
            base_url + "/api/requests", json=payload(full_name="  "), timeout=5
        )
        assert response.status_code == 400
        assert "ФИО" in response.json()["error"]

    def test_bad_role(self, base_url):
        response = requests.post(
            base_url + "/api/requests", json=payload(role="hacker"), timeout=5
        )
        assert response.status_code == 400

    @pytest.mark.parametrize("days", [0, -1, 31, 100])
    def test_bad_days(self, base_url, days):
        response = requests.post(
            base_url + "/api/requests", json=payload(days=days), timeout=5
        )
        assert response.status_code == 400

    def test_unknown_model(self, base_url):
        response = requests.post(
            base_url + "/api/requests", json=payload(model_id=99), timeout=5
        )
        assert response.status_code == 404
        assert "не найден" in response.json()["error"]

    def test_invalid_json(self, base_url):
        response = requests.post(
            base_url + "/api/requests", data="{oops", timeout=5,
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 400

    def test_no_free_units(self, base_url):
        first = requests.post(base_url + "/api/requests", json=payload(), timeout=5)
        second = requests.post(base_url + "/api/requests", json=payload(), timeout=5)
        third = requests.post(base_url + "/api/requests", json=payload(), timeout=5)
        assert first.status_code == 201
        assert second.status_code == 201
        assert third.status_code == 409
        assert "нет свободных" in third.json()["error"].lower()

    def test_concurrent_requests_are_unique(self, base_url):
        def send(index):
            return requests.post(
                base_url + "/api/requests",
                json=payload(full_name=f"Пользователь {index}"), timeout=10,
            ).status_code

        with ThreadPoolExecutor(max_workers=10) as pool:
            statuses = list(pool.map(send, range(20)))
        assert statuses.count(201) == 2
        assert statuses.count(409) == 18

        response = requests.get(base_url + "/api/report", timeout=5)
        assert response.json()["requests_total"] == 2
