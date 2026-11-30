## @file validation.py
#  @brief Валидация запросов веб-адаптера
#  @author Колганов И.А.
#  @date 2026-11-30
#  @version 2.1

from datetime import date, timedelta

from src.domain import UserRole, ValidationError

MAX_QUANTITY = 5
ROLE_MAP = {
    "student": UserRole.STUDENT,
    "teacher": UserRole.TEACHER,
    "guest": None,
}


## @brief Проверить данные заявки
def validate_request(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValidationError("Ожидается JSON-объект")
    full_name = str(payload.get("full_name", "")).strip()
    if not full_name:
        raise ValidationError("Укажите ФИО")
    role = parse_role(payload)
    model_id, days, quantity = parse_numbers(payload)
    start = parse_start(payload)
    return {
        "full_name": full_name, "role": role, "model_id": model_id,
        "days": days, "quantity": quantity, "start": start,
        "end": start + timedelta(days=days),
    }


## @brief Проверить данные предварительного расчёта
def validate_quote(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValidationError("Ожидается JSON-объект")
    role = parse_role(payload)
    model_id, days, quantity = parse_numbers(payload)
    return {
        "role": role, "model_id": model_id,
        "days": days, "quantity": quantity,
    }


def parse_role(payload: dict) -> str:
    role = str(payload.get("role", "student")).strip()
    if role not in ROLE_MAP:
        raise ValidationError("Роль должна быть student, teacher или guest")
    return role


def parse_numbers(payload: dict):
    model_id = _as_int(payload.get("model_id"), "Выберите модель техники")
    days = _as_int(payload.get("days", 0), "Срок аренды должен быть числом")
    raw_quantity = payload.get("quantity", 1)
    if raw_quantity is None or raw_quantity == "":
        raw_quantity = 1
    quantity = _as_int(raw_quantity, "Количество единиц должно быть числом")
    if not 1 <= days <= 30:
        raise ValidationError("Срок аренды должен быть от 1 до 30 суток")
    if not 1 <= quantity <= MAX_QUANTITY:
        raise ValidationError(f"Количество единиц — от 1 до {MAX_QUANTITY}")
    return model_id, days, quantity


def parse_start(payload: dict) -> date:
    start = payload.get("start_date") or date.today() + timedelta(days=1)
    if isinstance(start, date):
        return start
    try:
        return date.fromisoformat(str(start))
    except ValueError as exc:
        raise ValidationError("Некорректная дата начала") from exc


def _as_int(value, message: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(message) from exc
