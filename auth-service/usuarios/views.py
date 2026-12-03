import os
from datetime import datetime, timedelta, timezone
import jwt
from django.contrib.auth import authenticate, get_user_model
from django.db import connection
from django.http import JsonResponse
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .middleware import counts, lock

def metrics(request):
    with lock:
        return JsonResponse({'status': 'up', **counts})

def decode(token):
    return jwt.decode(token, os.environ['JWT_SECRET'], algorithms=['HS256'], issuer='auth-service', audience='catalog-service', options={'require': ['sub', 'iss', 'aud', 'scope', 'iat', 'exp']})

@api_view(['POST'])
def login(request):
    user = authenticate(request, username=request.data.get('username'), password=request.data.get('password'))
    if user is None or not user.is_active:
        return Response({'detail': 'Credenciales incorrectas'}, status=401)
    now = datetime.now(timezone.utc)
    scope = 'catalog:read catalog:write' if user.is_staff else 'catalog:read'
    token = jwt.encode({'sub': str(user.pk), 'iss': 'auth-service', 'aud': 'catalog-service', 'scope': scope, 'iat': now, 'exp': now + timedelta(minutes=30)}, os.environ['JWT_SECRET'], algorithm='HS256')
    return Response({'token': token})

@api_view(['GET'])
def verify(request):
    try:
        prefix, token = request.headers.get('Authorization', '').split()
        if prefix.lower() != 'bearer':
            raise ValueError()
        claims = decode(token)
        if not isinstance(claims['scope'], str) or not get_user_model().objects.filter(pk=int(claims['sub']), is_active=True).exists():
            raise ValueError()
        return Response({'valid': True, 'sub': claims['sub']})
    except (ValueError, jwt.PyJWTError):
        return Response({'detail': 'Token inválido'}, status=401)

def live(request):
    return JsonResponse({'status': 'ok'})

def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
        return JsonResponse({'status': 'ok'})
    except Exception:
        return JsonResponse({'status': 'unavailable'}, status=503)
