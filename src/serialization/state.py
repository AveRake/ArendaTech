## @file state.py
#  @brief Сохранение и восстановление состояния проекта
#  @author Арсланов В.Д.
#  @date 2026-10-05
#  @version 2.0

from ..domain import NotificationJournal
from ..registry import RentalRegistry
from .equipment import (
    category_from_dict, category_to_dict, model_from_dict, model_to_dict,
    unit_from_dict, unit_to_dict,
)
from .issues import (
    fine_from_dict, fine_to_dict, issue_from_dict, issue_to_dict,
    notification_from_dict, notification_to_dict,
)
from .people import person_from_dict, person_to_dict
from .requests import request_from_dict, request_to_dict

STATE_VERSION = 2


## @brief Состояние реестра и журнала -> словарь
def dump_state(registry: RentalRegistry, journal: NotificationJournal) -> dict:
    categories = {model.category.id: model.category for model in registry.models()}
    return {
        "version": STATE_VERSION,
        "counters": registry.counters,
        "categories": [category_to_dict(item) for item in categories.values()],
        "people": [person_to_dict(item) for item in registry.people()],
        "models": [model_to_dict(item) for item in registry.models()],
        "units": [unit_to_dict(item) for item in registry.units()],
        "requests": [request_to_dict(item) for item in registry.requests()],
        "issues": [issue_to_dict(item) for item in registry.issues()],
        "fines": [fine_to_dict(item) for item in registry.fines()],
        "notifications": [notification_to_dict(item) for item in journal.all()],
    }


## @brief Словарь -> состояние реестра и журнала
def load_state(data: dict):
    registry = RentalRegistry()
    journal = NotificationJournal()

    people = {}
    for item in data.get("people", []):
        person = person_from_dict(item)
        people[person.id] = registry.add_person(person)

    categories = {}
    for item in data.get("categories", []):
        category = category_from_dict(item)
        categories[category.id] = category

    models = {}
    for item in data.get("models", []):
        model = model_from_dict(item, categories[item["category_id"]])
        models[model.id] = registry.add_model(model)

    units = {}
    for item in data.get("units", []):
        unit = unit_from_dict(item, models[item["model_id"]])
        units[unit.id] = registry.add_unit(unit)

    requests = {}
    for item in data.get("requests", []):
        request = request_from_dict(
            item,
            people[item["user_id"]],
            [units[unit_id] for unit_id in item["unit_ids"]],
        )
        requests[request.id] = registry.add_request(request)

    issues = {}
    for item in data.get("issues", []):
        issue = issue_from_dict(item, requests)
        issues[issue.id] = registry.add_issue(issue)

    for item in data.get("fines", []):
        registry.add_fine(fine_from_dict(item, people, issues))

    for item in data.get("notifications", []):
        journal._items.append(notification_from_dict(item, people))

    registry.restore_counters(data.get("counters", {}))
    return registry, journal
