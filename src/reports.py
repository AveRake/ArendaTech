## @file reports.py
#  @brief Отчётность по проекту «АрендаТех»
#  @author Арсланов В.Д.
#  @date 2026-10-05
#  @version 2.0

from collections import Counter
from datetime import date

from .domain import RequestStatus
from .registry import RentalRegistry


## @brief Сводный отчёт по заявкам, выдачам и штрафам
class RentalReport:
    def __init__(self, registry: RentalRegistry):
        self._registry = registry

    ## @brief Собрать статистику проекта
    #  @return Словарь показателей
    def statistics(self) -> dict:
        requests = self._registry.requests()
        issues = self._registry.issues()
        fines = self._registry.fines()
        by_status = Counter(request.status.value for request in requests)
        revenue = sum(
            request.price.total for request in requests
            if request.price is not None
            and request.status is not RequestStatus.REJECTED
        )
        fines_total = sum(fine.amount for fine in fines)
        fines_unpaid = sum(fine.amount for fine in fines if not fine.paid)
        popular = Counter(
            unit.model.name for request in requests for unit in request.units
        )
        by_category = self._category_counts()
        return {
            "requests_total": len(requests),
            "requests_by_status": dict(by_status),
            "issues_total": len(issues),
            "issues_open": sum(1 for issue in issues if issue.is_open),
            "overdue_open": len(self._registry.overdue_issues()),
            "revenue": round(revenue, 2),
            "fines_total": round(fines_total, 2),
            "fines_unpaid": round(fines_unpaid, 2),
            "popular_models": popular.most_common(3),
            "by_category": dict(by_category),
            "units_total": len(self._registry.units()),
            "units_available": sum(
                1 for unit in self._registry.units() if unit.is_available()
            ),
        }

    def _category_counts(self) -> dict:
        return dict(Counter(
            unit.model.category.name for unit in self._registry.units()
        ))

    ## @brief Открытые выдачи
    def active_issues(self) -> list:
        return self._registry.active_issues()

    ## @brief Текстовое представление отчёта
    def to_text(self) -> str:
        stats = self.statistics()
        lines = [
            "ОТЧЁТ «АРЕНДАТЕХ»",
            f"Заявок: {stats['requests_total']}",
            "По статусам: " + ", ".join(
                f"{name} — {count}"
                for name, count in stats["requests_by_status"].items()
            ),
            f"Выдач: {stats['issues_total']}, открыто: {stats['issues_open']}, "
            f"просрочено: {stats['overdue_open']}",
            f"Оборот аренды: {stats['revenue']:.2f} ₽",
            f"Штрафы: {stats['fines_total']:.2f} ₽, "
            f"не оплачено: {stats['fines_unpaid']:.2f} ₽",
            f"Единиц техники: {stats['units_total']}, "
            f"доступно: {stats['units_available']}",
        ]
        if stats["by_category"]:
            lines.append("Категории: " + ", ".join(
                f"{name} — {count} ед."
                for name, count in stats["by_category"].items()
            ))
        if stats["popular_models"]:
            lines.append("Популярные модели: " + ", ".join(
                f"{name} ({count})" for name, count in stats["popular_models"]
            ))
        return "\n".join(lines)
