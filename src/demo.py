## @file demo.py
#  @brief Демонстрационный сценарий «АрендаТех»
#  @author Ильин А.С.
#  @date 2026-10-05
#  @version 2.0
#
#  @details Сценарий: каталог -> заявка -> согласование -> выдача ->
#  возврат с повреждением и просрочкой -> отчёт.

from datetime import date, timedelta

from .domain import ReturnCondition, UserRole
from .service import RentalService


## @brief Создать сервис с демонстрационным каталогом
def build_demo_service() -> RentalService:
    service = RentalService()

    student = service.add_student(
        "Иванов Иван Иванович", "ivanov@edu.hse.ru", "+7 999 000-00-01",
        "С-240101", "ИТ-01", "ФИТ",
    )
    teacher = service.add_teacher(
        "Петрова Анна Сергеевна", "petrova@edu.hse.ru", "+7 999 000-00-02",
        "Кафедра информатики", "доцент",
    )
    admin = service.add_employee(
        "Сидоров Пётр Алексеевич", "sidorov@edu.hse.ru", "+7 999 000-00-03",
        "Т-100", UserRole.ADMINISTRATOR,
    )
    technician = service.add_employee(
        "Кузнецов Олег Викторович", "kuznetsov@edu.hse.ru", "+7 999 000-00-04",
        "Т-101", UserRole.TECHNICIAN,
    )

    laptops = service.add_category("Ноутбуки", 0.5)
    projectors = service.add_category("Проекторы", 1.0)
    cameras = service.add_category("Фототехника", 1.5)

    laptop = service.add_model(
        "Ноутбук Lenovo ThinkPad E14", laptops, "16 ГБ / 512 ГБ SSD", 500.0
    )
    projector = service.add_model(
        "Проектор Epson EB-X51", projectors, "XGA, 3800 лм", 700.0
    )
    camera = service.add_model(
        "Фотоаппарат Canon EOS 250D", cameras, "24 Мп, kit 18-55", 900.0
    )

    units = {
        "laptop": service.add_unit(laptop, "INV-NB-001"),
        "projector": service.add_unit(projector, "INV-PR-001"),
        "camera": service.add_unit(camera, "INV-CM-001"),
    }
    service.demo_people = {
        "student": student, "teacher": teacher,
        "admin": admin, "technician": technician,
    }
    service.demo_models = {
        "laptop": laptop, "projector": projector, "camera": camera,
    }
    service.demo_units = units
    return service


## @brief Выполнить демонстрационный сценарий и напечатать шаги
def run_demo(today: date | None = None) -> int:
    today = today or date.today()
    service = build_demo_service()
    people = service.demo_people
    units = service.demo_units

    print("=" * 68)
    print("ДЕМОНСТРАЦИЯ ПК «АРЕНДАТЕХ» — версия 2.0")
    print("=" * 68)

    start = today + timedelta(days=1)
    end = start + timedelta(days=10)
    print(f"\n[1] Студент {people['student'].get_fio()} оформляет заявку")
    print(f"    Ноутбук INV-NB-001, период {start} — {end} (10 суток)")
    request = service.create_request(
        people["student"], [units["laptop"]], start, end
    )
    print(f"    Заявка №{request.id}: статус «{request.status.value}»")
    print(f"    Стоимость без скидок: {request.price.subtotal:.2f} ₽")
    print(f"    Скидки: {service.pricing.describe(request.price)}")
    print(f"    Итого: {request.price.total:.2f} ₽")

    print(f"\n[2] Администратор {people['admin'].get_fio()} согласует заявку")
    service.approve_request(request, people["admin"])
    print(f"    Статус: «{request.status.value}»")

    print(f"\n[3] Техник {people['technician'].get_fio()} выдаёт технику")
    issue = service.issue_equipment(request, people["technician"], start)
    print(f"    Выдача №{issue.id}, единица: {units['laptop'].status.value}")

    print("\n[4] Возврат с просрочкой на 2 суток и повреждением")
    return_date = end + timedelta(days=2)
    fines = service.return_equipment(
        issue, people["technician"], return_date, ReturnCondition.DAMAGED
    )
    print(f"    Заявка №{request.id}: «{request.status.value}»")
    print(f"    Единица: {units['laptop'].status.value}")
    for fine in fines:
        print(f"    Штраф «{fine.reason.value}»: {fine.amount:.2f} ₽")
    print(f"    Итого штрафов: {sum(f.amount for f in fines):.2f} ₽")

    print("\n[5] Преподаватель оформляет заявку на проектор")
    t_start = today + timedelta(days=3)
    t_end = t_start + timedelta(days=5)
    teacher_request = service.create_request(
        people["teacher"], [units["projector"]], t_start, t_end
    )
    print(f"    Заявка №{teacher_request.id}: "
          f"{teacher_request.price.total:.2f} ₽ "
          f"({service.pricing.describe(teacher_request.price)})")

    print("\n[6] Сводный отчёт")
    print(service.report().to_text())

    print("\n[7] Уведомления журнала")
    for notification in service.journal.all():
        print(f"    #{notification.id} — {notification.message}")

    print("\n[8] Сохранение состояния в JSON")
    repository = service.save("data/demo_state.json")
    print(f"    Файл: {repository.path}")

    print("\nДемонстрация завершена успешно.")
    return 0
