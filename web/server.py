## @file server.py
#  @brief HTTP-сервер веб-адаптера «АрендаТех»
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.0

import argparse
from http.server import ThreadingHTTPServer

from .application import RentalWebApp
from .handlers import RentalRequestHandler


## @brief HTTP-сервер приложения
class RentalHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128


## @brief Создать сервер на указанном порту
def make_server(port: int = 8000, units_per_model: int = 40):
    server = RentalHTTPServer(("127.0.0.1", port), RentalRequestHandler)
    server.app = RentalWebApp(units_per_model)
    return server


## @brief Запуск веб-адаптера
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Веб-адаптер «АрендаТех»")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--units", type=int, default=40)
    args = parser.parse_args(argv)
    server = make_server(args.port, args.units)
    print(f"АрендаТех: http://127.0.0.1:{server.server_port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nОстановлено")
    finally:
        server.server_close()
    return 0
