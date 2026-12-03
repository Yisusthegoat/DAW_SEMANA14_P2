import os
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, Mock
import jwt
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

@patch.dict(os.environ, {'JWT_SECRET': 'test-secret-that-is-long-enough-for-hs256', 'AUTH_URL': 'http://auth-service:8000'})
@override_settings(CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache', 'LOCATION': 'unit-tests'}})
class CatalogTests(TestCase):
    def token(self, scope):
        now = datetime.now(timezone.utc)
        return jwt.encode({'sub':'1', 'iss':'auth-service', 'aud':'catalog-service', 'scope':scope, 'iat':now, 'exp':now + timedelta(minutes=5)}, os.environ['JWT_SECRET'], algorithm='HS256')

    def test_missing_token(self):
        self.assertEqual(APIClient().get('/api/productos/').status_code, 401)

    def test_non_string_scope_is_rejected(self):
        response = APIClient().get('/api/productos/', HTTP_AUTHORIZATION='Bearer ' + self.token(42))
        self.assertEqual(response.status_code, 401)

    @patch('productos.views.requests.Session.get', return_value=Mock(status_code=200))
    def test_read_scope_cannot_write(self, mock_get):
        client = APIClient()
        response = client.post('/api/productos/', {'nombre':'A', 'categoria':'B', 'precio':'1.00', 'stock':1}, format='json', HTTP_AUTHORIZATION='Bearer ' + self.token('catalog:read'))
        self.assertEqual(response.status_code, 403)

    @patch('productos.views.requests.Session.get', return_value=Mock(status_code=200))
    def test_create(self, mock_get):
        client = APIClient()
        response = client.post('/api/productos/', {'nombre':'A', 'categoria':'B', 'precio':'1.00', 'stock':1}, format='json', HTTP_AUTHORIZATION='Bearer ' + self.token('catalog:read catalog:write'))
        self.assertEqual(response.status_code, 201)
