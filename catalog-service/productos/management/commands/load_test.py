import json
import statistics
import time
import requests
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument('--seconds', type=int, default=45)
        parser.add_argument('--url', default='http://catalog-service:8000/health/')

    def handle(self, *args, **options):
        end = time.monotonic() + options['seconds']
        latencies = []
        success = 0
        failures = 0
        while time.monotonic() < end:
            start = time.monotonic()
            try:
                response = requests.get(options['url'], timeout=5)
                success += response.status_code == 200
                failures += response.status_code != 200
            except requests.RequestException:
                failures += 1
            latencies.append(round((time.monotonic() - start) * 1000, 2))
            time.sleep(0.5)
        self.stdout.write(json.dumps({'requests': len(latencies), 'success': success, 'failures': failures, 'mean_ms': round(statistics.mean(latencies), 2) if latencies else None, 'max_ms': max(latencies) if latencies else None}))
