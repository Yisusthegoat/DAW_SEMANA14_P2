import logging
import json
import uuid
import time
import threading

log = logging.getLogger('request')
counts = {'requests': 0, 'success': 0, 'errors': 0, 'duration_seconds': 0.0}
lock = threading.Lock()

class RequestIDMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        start = time.monotonic()
        try:
            request.request_id = str(uuid.UUID(request.headers.get('X-Request-ID', '')))
        except ValueError:
            request.request_id = str(uuid.uuid4())
        response = self.get_response(request)
        with lock:
            counts['requests'] += 1
            counts['success' if response.status_code < 400 else 'errors'] += 1
            counts['duration_seconds'] += time.monotonic() - start
        response['X-Request-ID'] = request.request_id
        log.info(json.dumps({'request_id': request.request_id, 'method': request.method, 'path': request.path, 'status': response.status_code, 'duration_ms': round((time.monotonic()-start)*1000, 2)}))
        return response
