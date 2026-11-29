## @file app.py
#  @brief Точка входа веб-адаптера «АрендаТех»
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.0
#
#  @details Совместимый фасад: запуск `python -m web.app --port 8000`.

from .application import RentalWebApp
from .handlers import RentalRequestHandler
from .server import RentalHTTPServer, make_server, main

__all__ = [
    "RentalWebApp", "RentalRequestHandler", "RentalHTTPServer",
    "make_server", "main",
]

if __name__ == "__main__":
    raise SystemExit(main())
