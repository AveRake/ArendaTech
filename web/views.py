## @file views.py
#  @brief Представление заявок для веб-адаптера
#  @author Колганов И.А.
#  @date 2026-11-30
#  @version 2.1

from src.domain import Fine


## @brief Найти выдачу по номеру заявки
def find_issue(registry, request_id: int):
    for issue in registry.issues():
        if issue.request.id == request_id:
            return issue
    return None


## @brief Штрафы, привязанные к выдаче
def fines_for(registry, issue) -> list:
    if issue is None:
        return []
    return [
        fine for fine in registry.fines()
        if fine.issue is not None and fine.issue.id == issue.id
    ]


## @brief Представление заявки для API и интерфейса
def request_view(request, registry) -> dict:
    issue = find_issue(registry, request.id)
    fines = fines_for(registry, issue)
    models = sorted({unit.model.name for unit in request.units})
    return {
        "id": request.id,
        "status": request.status.value,
        "status_code": request.status.name.lower(),
        "user": request.user.get_fio(),
        "role": _role_title(request.user),
        "role_code": _role_code(request.user),
        "models": models,
        "model": models[0] if models else "",
        "inventory_number": request.units[0].inventory_number,
        "units": [unit.inventory_number for unit in request.units],
        "unit_count": len(request.units),
        "start_date": request.start_date.isoformat(),
        "end_date": request.end_date.isoformat(),
        "days": request.days,
        "subtotal": _price(request, "subtotal"),
        "discount_amount": _price(request, "discount_amount"),
        "discounts": list(request.price.lines) if request.price else [],
        "total": _price(request, "total"),
        "reject_reason": request.reject_reason,
        "issue": _issue_view(issue) if issue else None,
        "fines_total": round(sum(fine.amount for fine in fines), 2),
        "fines": [_fine_view(fine) for fine in fines],
    }


def _issue_view(issue) -> dict:
    return {
        "id": issue.id,
        "issue_date": issue.issue_date.isoformat(),
        "return_date": (issue.return_date.isoformat()
                        if issue.return_date else None),
        "condition": issue.condition.value if issue.condition else None,
    }


def _fine_view(fine: Fine) -> dict:
    return {"reason": fine.reason.value, "amount": fine.amount}


def _price(request, field: str) -> float:
    return getattr(request.price, field) if request.price else 0.0


def _role_title(user) -> str:
    role = getattr(user, "role", None)
    return role.title if role else "Гость"


def _role_code(user) -> str:
    role = getattr(user, "role", None)
    return role.value if role else "guest"
