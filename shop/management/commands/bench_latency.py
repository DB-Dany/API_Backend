from __future__ import annotations

import statistics
import time
import urllib.request

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Замер latency API (простая проверка эффекта кеширования Redis/cachalot)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--url",
            default="http://127.0.0.1:8000/api/shop/products/",
            help="URL эндпоинта для замера",
        )
        parser.add_argument(
            "--n",
            type=int,
            default=30,
            help="Количество запросов",
        )

    def handle(self, *args, **options):
        url: str = options["url"]
        n: int = options["n"]

        self.stdout.write(self.style.NOTICE(f"Benchmarking {url} with n={n}"))

        timings = []
        for _ in range(n):
            t0 = time.perf_counter()
            with urllib.request.urlopen(url, timeout=10) as resp:
                resp.read()  # читаем тело
            timings.append((time.perf_counter() - t0) * 1000.0)  # ms

        avg = statistics.mean(timings)
        p95 = statistics.quantiles(timings, n=20)[18] if len(timings) >= 20 else sorted(timings)[int(0.95 * (len(timings)-1))]
        self.stdout.write(f"avg: {avg:.2f} ms")
        self.stdout.write(f"p95: {p95:.2f} ms")
        self.stdout.write(f"min: {min(timings):.2f} ms")
        self.stdout.write(f"max: {max(timings):.2f} ms")
