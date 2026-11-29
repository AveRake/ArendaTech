## @mainpage Приложение «АрендаТех» (версия 2.0)
#  @brief Сервис аренды техники для учебных учреждений
#  @author Арсланов В.Д.
#  @date 2026-02-10
#  @version 2.0
#
#  @details Программный комплекс предназначен для автоматизации выдачи
#  во временное пользование технических средств (ноутбуков, проекторов,
#  фото-/видеотехники) студентам и преподавателям. Версия 2.0 включает
#  расчёт стоимости со скидками, штрафы, жизненный цикл заявки,
#  JSON-хранилище, интерфейс командной строки и веб-адаптер.
#
#  @par Ключевые классы:
#  - @ref Person, @ref Student, @ref Teacher, @ref Guest, @ref Employee
#  - @ref Category, @ref EquipmentModel, @ref EquipmentUnit
#  - @ref Request, @ref Issue, @ref Fine, @ref Notification
#  - @ref RentalService, @ref RequestDesk, @ref IssueDesk
#  - @ref PriceCalculator, @ref FineCalculator, @ref RentalRegistry
#
#  @par Пакеты и модули:
#  - @ref domain — предметная область (enums, people, equipment, request,
#    issue, fine, notification)
#  - @ref pricing — скидки и расчёт стоимости
#  - @ref fines — правила начисления штрафов
#  - @ref requests — сценарии оформления и обработки заявок
#  - @ref issues — сценарии выдачи и возврата
#  - @ref registry — реестр объектов и идентификаторы
#  - @ref repository — JSON-хранилище состояния
#  - @ref serialization — сохранение и восстановление объектов
#  - @ref reports — сводная отчётность
#  - @ref service — фасад сервисного слоя
#  - @ref web.app — веб-адаптер
#  - @ref code_metrics — анализатор метрик кода
#
#  @page Storage Работа с хранилищем
#  @brief JSON-хранилище состояния проекта
#
#  Состояние реестра сохраняется в JSON-файл модулем @ref repository.
#  Запись выполняется атомарно через временный файл и os.replace,
#  ссылки между заявками, выдачами и штрафами восстанавливаются
#  по идентификаторам.
#
#  @page WebUI Пользовательский интерфейс
#  @brief Веб-адаптер на стандартной библиотеке Python
#
#  Модуль @ref web.app публикует сервис RentalService по HTTP:
#  GET / — форма заявки и каталог, GET /api/models — каталог,
#  POST /api/requests — создание заявки. Бизнес-логика не дублируется.
