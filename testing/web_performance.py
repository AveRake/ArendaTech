## @file web_performance.py
#  @brief Сценарный тест производительности веб-адаптера
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.0

import argparse
import json
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from web.app import make_server


## @brief Запустить сервер в фоновом потоке
def start_server(units: int):
    server = make_server(0, units_per_model=units)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


## @brief Один сценарий: GET / и POST /api/requests
def scenario(base_url: str, index: int, start_date: str):
    started = time.perf_counter()
    page = requests.get(base_url + "/", timeout=10)
    page.raise_for_status()
    get_time = time.perf_counter() - started
    payload = {
        "full_name": f"Виртуальный пользователь {index}",
        "role": "student" if index % 2 == 0 else "teacher",
        "model_id": 1,
        "start_date": start_date,
        "days": 3,
    }
    post_started = time.perf_counter()
    response = requests.post(base_url + "/api/requests", json=payload, timeout=10)
    post_time = time.perf_counter() - post_started
    return {
        "status": response.status_code,
        "get_ms": get_time * 1000,
        "post_ms": post_time * 1000,
        "total_ms": (time.perf_counter() - started) * 1000,
        "body": response.json(),
    }


## @brief Процентиль выборки
def percentile(values, fraction):
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = min(len(ordered) - 1, int(round(fraction * (len(ordered) - 1))))
    return round(ordered[index], 1)


## @brief Выполнить нагрузочный сценарий
def run(users: int, concurrency: int, units: int):
    server, thread = start_server(units)
    base_url = f"http://127.0.0.1:{server.server_port}"
    base_date = date.today() + timedelta(days=1)
    started = time.perf_counter()
    jobs = []
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        for index in range(users):
            wave = index // units
            start = (base_date + timedelta(days=wave * 4)).isoformat()
            jobs.append(pool.submit(scenario, base_url, index, start))
        results = [job.result() for job in jobs]
    duration = time.perf_counter() - started
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)

    successes = [item for item in results if item["status"] == 201]
    failures = [item for item in results if item["status"] != 201]
    report = {
        "users": users,
        "concurrency": concurrency,
        "units_per_model": units,
        "success": len(successes),
        "errors": len(failures),
        "duration_s": round(duration, 2),
        "throughput": round(len(successes) / duration, 1),
        "get_avg_ms": round(statistics.mean(i["get_ms"] for i in results), 1),
        "get_p95_ms": percentile([i["get_ms"] for i in results], 0.95),
        "get_p99_ms": percentile([i["get_ms"] for i in results], 0.99),
        "post_avg_ms": round(statistics.mean(i["post_ms"] for i in results), 1),
        "post_p95_ms": percentile([i["post_ms"] for i in results], 0.95),
        "post_p99_ms": percentile([i["post_ms"] for i in results], 0.99),
        "total_avg_ms": round(statistics.mean(i["total_ms"] for i in results), 1),
        "total_p95_ms": percentile([i["total_ms"] for i in results], 0.95),
        "total_p99_ms": percentile([i["total_ms"] for i in results], 0.99),
        "unique_ids": len({item["body"].get("id") for item in successes}),
    }
    return report


## @brief Точка входа
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Нагрузка веб-адаптера")
    parser.add_argument("--users", type=int, default=240)
    parser.add_argument("--concurrency", type=int, default=20)
    parser.add_argument("--units", type=int, default=40)
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args(argv)
    report = run(args.users, args.concurrency, args.units)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "lab5_web_performance.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    text = "\n".join(f"{key}: {value}" for key, value in report.items())
    (args.out / "lab5_web_performance.txt").write_text(text + "\n",
                                                       encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
