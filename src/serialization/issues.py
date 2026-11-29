## @file issues.py
#  @brief Сериализация выдач, штрафов и уведомлений
#  @author Арсланов В.Д.
#  @date 2026-10-05
#  @version 2.0

from ..domain import Fine, FineReason, Issue, Notification, ReturnCondition


def issue_to_dict(issue: Issue) -> dict:
    return {
        "id": issue.id,
        "request_id": issue.request.id,
        "issue_date": issue.issue_date.isoformat(),
        "return_date": issue.return_date.isoformat() if issue.return_date else None,
        "condition": issue.condition.value if issue.condition else None,
    }


## @brief Восстановить выдачу
#  @details Ссылка на заявку берётся по индексу, а не по первой заявке
#  в списке (исправление дефекта из ЛР3).
def issue_from_dict(data: dict, requests_by_id: dict) -> Issue:
    request = requests_by_id[data["request_id"]]
    issue = Issue(data["id"], request, data["issue_date"])
    if data.get("return_date"):
        issue.close(data["return_date"], ReturnCondition(data["condition"]))
    return issue


def fine_to_dict(fine: Fine) -> dict:
    return {
        "id": fine.id,
        "reason": fine.reason.value,
        "amount": fine.amount,
        "user_id": fine.user.id if fine.user else None,
        "issue_id": fine.issue.id if fine.issue else None,
        "paid": fine.paid,
    }


def fine_from_dict(data: dict, people_by_id: dict, issues_by_id: dict) -> Fine:
    fine = Fine(
        data["id"], FineReason(data["reason"]), data["amount"],
        people_by_id.get(data.get("user_id")),
        issues_by_id.get(data.get("issue_id")),
    )
    if data.get("paid"):
        fine.pay()
    return fine


def notification_to_dict(notification: Notification) -> dict:
    return {
        "id": notification.id,
        "message": notification.message,
        "date": notification.date.isoformat(),
        "recipient_id": notification.recipient.id if notification.recipient else None,
    }


def notification_from_dict(data: dict, people_by_id: dict) -> Notification:
    from datetime import date
    return Notification(
        data["id"], data["message"], date.fromisoformat(data["date"]),
        people_by_id.get(data.get("recipient_id")),
    )
