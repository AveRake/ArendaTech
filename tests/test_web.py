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


@pytest.fixture
def server_three():
    httpd = make_server(0, units_per_model=3)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield httpd
    httpd.shutdown()
    httpd.server_close()
    thread.join(timeout=5)


@pytest.fixture
def base_url_three(server_three):
    return f"http://127.0.0.1:{server_three.server_port}"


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
        assert len(models) == 8
        assert models[0]["units_total"] == 2
        assert models[0]["units_available"] == 2
        assert {model["category"] for model in models} >= {
            "Ноутбуки", "Проекторы", "Фототехника", "Планшеты",
        }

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
        assert "свободно" in third.json()["error"].lower()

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


class TestRequestsList:
    def test_initially_empty(self, base_url):
        response = requests.get(base_url + "/api/requests", timeout=5)
        assert response.status_code == 200
        assert response.json()["requests"] == []

    def test_two_requests_are_visible(self, base_url):
        first = requests.post(base_url + "/api/requests", json=payload(), timeout=5)
        second = requests.post(
            base_url + "/api/requests",
            json=payload(full_name="Петрова Анна", role="teacher"), timeout=5,
        )
        assert first.status_code == 201
        assert second.status_code == 201
        data = requests.get(base_url + "/api/requests", timeout=5).json()
        assert len(data["requests"]) == 2
        assert [item["id"] for item in data["requests"]] == [2, 1]
        assert data["requests"][0]["user"] == "Петрова Анна"
        assert data["requests"][0]["role"] == "Преподаватель"


class TestQuoteAndQuantity:
    def test_quote_matches_create(self, base_url):
        quote = requests.post(base_url + "/api/quote", json={
            "role": "student", "model_id": 1, "days": 10, "quantity": 1,
        }, timeout=5)
        assert quote.status_code == 200
        assert quote.json()["total"] == 4275.0
        assert len(quote.json()["discounts"]) == 2

        created = requests.post(
            base_url + "/api/requests", json=payload(days=10), timeout=5
        )
        assert created.status_code == 201
        assert created.json()["total"] == quote.json()["total"]

    def test_volume_discount_in_quote(self, base_url):
        response = requests.post(base_url + "/api/quote", json={
            "role": "guest", "model_id": 1, "days": 3, "quantity": 3,
        }, timeout=5)
        assert response.status_code == 200
        assert response.json()["total"] == 4365.0
        assert "Скидка за объём" in response.json()["discounts"][0]

    def test_request_with_quantity(self, base_url):
        response = requests.post(
            base_url + "/api/requests",
            json=payload(quantity=2), timeout=5,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["unit_count"] == 2
        assert len(data["units"]) == 2
        assert data["total"] == 2700.0

    def test_three_units_get_volume_discount(self, base_url_three):
        response = requests.post(
            base_url_three + "/api/requests",
            json=payload(quantity=3), timeout=5,
        )
        assert response.status_code == 201
        assert response.json()["total"] == 3928.5

    @pytest.mark.parametrize("quantity", [0, -1, 6, 99])
    def test_bad_quantity(self, base_url, quantity):
        response = requests.post(
            base_url + "/api/requests",
            json=payload(quantity=quantity), timeout=5,
        )
        assert response.status_code == 400

    def test_not_enough_units(self, base_url):
        response = requests.post(
            base_url + "/api/requests",
            json=payload(quantity=3), timeout=5,
        )
        assert response.status_code == 409
        assert "свободно" in response.json()["error"].lower()


class TestLifecycle:
    def create(self, base_url, **overrides):
        response = requests.post(
            base_url + "/api/requests", json=payload(**overrides), timeout=5
        )
        assert response.status_code == 201
        return response.json()

    def test_full_lifecycle(self, base_url):
        request = self.create(base_url)
        approve = requests.post(
            base_url + f"/api/requests/{request['id']}/approve", json={}, timeout=5
        )
        assert approve.status_code == 200
        assert approve.json()["status_code"] == "approved"

        issue = requests.post(
            base_url + f"/api/requests/{request['id']}/issue", json={}, timeout=5
        )
        assert issue.status_code == 200
        assert issue.json()["status_code"] == "issued"
        assert issue.json()["issue"]["issue_date"]

        returned = requests.post(
            base_url + f"/api/requests/{request['id']}/return",
            json={"condition": "damaged"}, timeout=5,
        )
        assert returned.status_code == 200
        assert returned.json()["status_code"] == "closed"
        assert returned.json()["fines_total"] == 250.0
        assert returned.json()["issue"]["condition"] == "Повреждена"

        listed = requests.get(base_url + "/api/requests", timeout=5).json()
        assert listed["requests"][0]["status_code"] == "closed"
        assert listed["requests"][0]["fines"][0]["reason"] == "Повреждение"

        report = requests.get(base_url + "/api/report", timeout=5).json()
        assert report["fines_total"] == 250.0

    def test_reject(self, base_url):
        request = self.create(base_url)
        response = requests.post(
            base_url + f"/api/requests/{request['id']}/reject",
            json={"reason": "Нет свободных единиц"}, timeout=5,
        )
        assert response.status_code == 200
        assert response.json()["status_code"] == "rejected"
        assert response.json()["reject_reason"] == "Нет свободных единиц"

    def test_issue_pending_request(self, base_url):
        request = self.create(base_url)
        response = requests.post(
            base_url + f"/api/requests/{request['id']}/issue", json={}, timeout=5
        )
        assert response.status_code == 409

    def test_return_without_issue(self, base_url):
        request = self.create(base_url)
        response = requests.post(
            base_url + f"/api/requests/{request['id']}/return",
            json={"condition": "good"}, timeout=5,
        )
        assert response.status_code == 400
        assert "открытой выдачи" in response.json()["error"]

    def test_unknown_request(self, base_url):
        response = requests.post(
            base_url + "/api/requests/999/approve", json={}, timeout=5
        )
        assert response.status_code == 404
