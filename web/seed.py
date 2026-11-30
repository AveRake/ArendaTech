## @file seed.py
#  @brief Демонстрационный каталог веб-стенда «АрендаТех»
#  @author Колганов И.А.
#  @date 2026-11-30
#  @version 2.1

from src.domain import UserRole


## @brief Заполнить сервис демонстрационным каталогом
#  @return (администратор, техник, список моделей)
def seed_catalog(service, units_per_model: int):
    admin = service.add_employee(
        "Администратор пункта выдачи", "admin@example.com",
        "+7 999 000-00-00", "T-100", UserRole.ADMINISTRATOR,
    )
    technician = service.add_employee(
        "Техник пункта выдачи", "tech@example.com",
        "+7 999 000-00-01", "T-101", UserRole.TECHNICIAN,
    )
    laptops = service.add_category("Ноутбуки", 0.5)
    projectors = service.add_category("Проекторы", 1.0)
    cameras = service.add_category("Фототехника", 1.5)
    tablets = service.add_category("Планшеты", 0.6)
    accessories = service.add_category("Аксессуары", 0.3)
    models = [
        service.add_model("Ноутбук Lenovo ThinkPad E14", laptops,
                          "16 ГБ / 512 ГБ SSD, 14\"", 500.0),
        service.add_model("Проектор Epson EB-X51", projectors,
                          "XGA, 3800 лм, HDMI", 700.0),
        service.add_model("Фотоаппарат Canon EOS 250D", cameras,
                          "24 Мп, kit 18-55", 900.0),
        service.add_model("Ноутбук Apple MacBook Air M2", laptops,
                          "8 ГБ / 256 ГБ SSD, 13.6\"", 900.0),
        service.add_model("Проектор BenQ MH733", projectors,
                          "Full HD, 4000 лм", 850.0),
        service.add_model("Фотоаппарат Sony Alpha A6400", cameras,
                          "24 Мп, kit 16-50", 1200.0),
        service.add_model("Планшет Apple iPad 10", tablets,
                          "10.9\", 64 ГБ, Wi-Fi", 400.0),
        service.add_model("Штатив Manfrotto MT055", accessories,
                          "Алюминий, 170 см", 200.0),
    ]
    for model in models:
        for index in range(1, units_per_model + 1):
            service.add_unit(model, f"INV-{model.id:02d}-{index:03d}")
    return admin, technician, models
