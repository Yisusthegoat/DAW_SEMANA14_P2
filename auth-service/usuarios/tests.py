import os
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

@patch.dict(os.environ, {'JWT_SECRET': 'test-secret-that-is-long-enough-for-hs256'})
class AuthTests(TestCase):
    def setUp(self):
        get_user_model().objects.create_user(username='alice', password='correct-password')
        self.client = APIClient()

    def test_login_and_verify(self):
        response = self.client.post('/api/auth/login/', {'username': 'alice', 'password': 'correct-password'}, format='json')
        self.assertEqual(response.status_code, 200)
        verified = self.client.get('/api/auth/verify/', HTTP_AUTHORIZATION='Bearer ' + response.data['token'])
        self.assertEqual(verified.status_code, 200)

    def test_bad_password(self):
        response = self.client.post('/api/auth/login/', {'username': 'alice', 'password': 'wrong'}, format='json')
        self.assertEqual(response.status_code, 401)
