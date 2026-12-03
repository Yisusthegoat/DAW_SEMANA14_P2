"""Pruebas HTTP reales; ejecutar dentro de la red Compose, sin imprimir secretos."""
import json
import os
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
import jwt
import requests

AUTH = os.getenv('AUTH_URL', 'http://auth-service:8000').rstrip('/')
CATALOG = os.getenv('CATALOG_URL', 'http://catalog-service:8000').rstrip('/')
results = []

def check(name, response, expected):
    ok = response.status_code == expected
    results.append({'test': name, 'expected': expected, 'actual': response.status_code, 'ok': ok})
    if not ok:
        print(json.dumps(results, indent=2))
        raise SystemExit(1)

def token_for(sub, scope, expiry):
    now = datetime.now(timezone.utc)
    return jwt.encode({'sub': sub, 'iss':'auth-service', 'aud':'catalog-service', 'scope':scope, 'iat':now - timedelta(minutes=2), 'exp':expiry}, os.environ['JWT_SECRET'], algorithm='HS256')

if '--dependency-down' in sys.argv:
    token = token_for('dependency-check', 'catalog:read', datetime.now(timezone.utc) + timedelta(minutes=5))
    start = time.monotonic()
    check('auth unavailable', requests.get(CATALOG + '/api/productos/', headers={'Authorization':'Bearer '+token}, timeout=30), 503)
    results[-1]['seconds'] = round(time.monotonic()-start, 2)
    check('dependency health', requests.get(CATALOG + '/health/', timeout=10), 503)
else:
    check('auth health', requests.get(AUTH+'/health/', timeout=5), 200)
    check('catalog health', requests.get(CATALOG+'/health/', timeout=5), 200)
    bad = requests.post(AUTH+'/api/auth/login/', json={'username':os.environ['LAB_USERNAME'], 'password':'wrong'}, timeout=5)
    check('bad credentials', bad, 401)
    login = requests.post(AUTH+'/api/auth/login/', json={'username':os.environ['LAB_USERNAME'], 'password':os.environ['LAB_PASSWORD']}, timeout=5)
    check('real login', login, 200)
    token = login.json()['token']
    sub = jwt.decode(token, options={'verify_signature':False})['sub']
    headers = {'Authorization':'Bearer '+token, 'X-Request-ID':str(uuid.uuid4())}
    check('missing token', requests.get(CATALOG+'/api/productos/', timeout=5), 401)
    expired = token_for(sub, 'catalog:read', datetime.now(timezone.utc)-timedelta(seconds=1))
    check('expired token', requests.get(CATALOG+'/api/productos/', headers={'Authorization':'Bearer '+expired}, timeout=5), 401)
    read = token_for(sub, 'catalog:read', datetime.now(timezone.utc)+timedelta(minutes=5))
    check('insufficient scope', requests.post(CATALOG+'/api/productos/', headers={'Authorization':'Bearer '+read}, json={}, timeout=10), 403)
    listing = requests.get(CATALOG+'/api/productos/', headers=headers, timeout=10)
    check('catalog and remote verification', listing, 200)
    if listing.headers.get('X-Request-ID') != headers['X-Request-ID']:
        raise SystemExit('Request ID mismatch')
    results.append({'test':'request id response', 'request_id': headers['X-Request-ID'], 'ok':True})
    if listing.json()['count'] < 20:
        raise SystemExit('Expected at least 20 products')
    check('invalid product', requests.post(CATALOG+'/api/productos/', headers=headers, json={'nombre':'bad','categoria':'test','precio':'-1','stock':-1}, timeout=10), 400)
    created = requests.post(CATALOG+'/api/productos/', headers=headers, json={'nombre':'Prueba API','categoria':'QA','precio':'5.00','stock':2}, timeout=10)
    check('create', created, 201)
    url = CATALOG+'/api/productos/'+str(created.json()['id'])+'/'
    check('retrieve', requests.get(url, headers=headers, timeout=10), 200)
    check('update', requests.patch(url, headers=headers, json={'stock':3}, timeout=10), 200)
    check('delete', requests.delete(url, headers=headers, timeout=10), 204)
    check('not found', requests.get(url, headers=headers, timeout=10), 404)
    check('auth metrics', requests.get(AUTH+'/metrics/', timeout=5), 200)
    check('catalog metrics', requests.get(CATALOG+'/metrics/', timeout=5), 200)
    for i in range(75):
        response = requests.get(CATALOG+'/api/productos/', headers=headers, timeout=10)
        if response.status_code == 429:
            check('throttling', response, 429)
            break
    else:
        raise SystemExit('Throttling not reached')
print(json.dumps(results, indent=2))
