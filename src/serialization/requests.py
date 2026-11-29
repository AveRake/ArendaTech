## @file requests.py
#  @brief Сериализация заявок и расчёта стоимости
#  @author Арсланов В.Д.
#  @date 2026-10-05
#  @version 2.0

from ..domain import Request, RequestStatus


def price_to_dict(price) -> dict | None:
    if price is None:
        return None
    return {
        "subtotal": price.subtotal,
        "total": price.total,
        "discount_amount": price.discount_amount,
        "lines": list(price.lines),
    }


def price_from_dict(data):
    if data is None:
        return None
    from ..pricing import PriceBreakdown
    return PriceBreakdown(
        subtotal=data["subtotal"],
        total=data["total"],
        discount_amount=data["discount_amount"],
        lines=tuple(data.get("lines", [])),
    )


def request_to_dict(request: Request) -> dict:
    return {
        "id": request.id,
        "user_id": request.user.id,
        "unit_ids": [unit.id for unit in request.units],
        "start_date": request.start_date.isoformat(),
        "end_date": request.end_date.isoformat(),
        "status": request.status.value,
        "price": price_to_dict(request.price),
        "reject_reason": request.reject_reason,
    }


def request_from_dict(data: dict, user, units) -> Request:
    request = Request(
        data["id"], user, units,
        data["start_date"], data["end_date"],
        RequestStatus(data["status"]),
        price_from_dict(data.get("price")),
    )
    if data.get("reject_reason"):
        request._reject_reason = data["reject_reason"]
    return request
