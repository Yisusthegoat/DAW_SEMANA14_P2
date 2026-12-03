import os
import requests

base = os.getenv('INGRESS_URL', 'http://ingress-nginx-controller.ingress-nginx.svc.cluster.local')
login = requests.post(base + '/api/auth/login/', json={'username': os.environ['LAB_USERNAME'], 'password': os.environ['LAB_PASSWORD']}, timeout=15)
print('login:', login.status_code)
login.raise_for_status()
response = requests.get(base + '/api/productos/', headers={'Authorization': 'Bearer ' + login.json()['token']}, timeout=15)
print('catalog:', response.status_code)
response.raise_for_status()
