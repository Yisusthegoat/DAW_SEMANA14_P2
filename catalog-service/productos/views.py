import os
import jwt
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from django.db import connection
from django.core.cache import cache
from django.http import JsonResponse
from rest_framework import serializers, viewsets, filters
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied, APIException
from rest_framework.authentication import BaseAuthentication
from rest_framework.permissions import IsAuthenticated
from .models import Producto
from .middleware import counts, lock

def metrics(request):
    with lock:
        return JsonResponse({'status': 'up', **counts})

class DependencyUnavailable(APIException):
    status_code = 503
    default_detail = 'Servicio de autenticación no disponible'

class Identity:
    is_authenticated = True
    def __init__(self, claims):
        self.claims = claims
        self.pk = claims['sub']

class JWTAuthentication(BaseAuthentication):
    def authenticate_header(self, request):
        return 'Bearer'
    def authenticate(self, request):
        header = request.headers.get('Authorization', '')
        try:
            scheme, token = header.split()
            if scheme.lower() != 'bearer':
                raise ValueError()
            claims = jwt.decode(token, os.environ['JWT_SECRET'], algorithms=['HS256'], issuer='auth-service', audience='catalog-service', options={'require': ['sub', 'iss', 'aud', 'scope', 'iat', 'exp']})
            if not isinstance(claims['scope'], str):
                raise ValueError()
        except (ValueError, jwt.PyJWTError):
            raise AuthenticationFailed('Token ausente o inválido')
        session = requests.Session()
        retry = Retry(total=3, backoff_factor=0.5, status_forcelist=[500, 502, 503, 504], allowed_methods=['GET'])
        session.mount('http://', HTTPAdapter(max_retries=retry))
        session.mount('https://', HTTPAdapter(max_retries=retry))
        try:
            response = session.get(os.environ['AUTH_URL'].rstrip('/') + '/api/auth/verify/', headers={'Authorization': header, 'X-Request-ID': request._request.request_id}, timeout=3)
        except requests.RequestException:
            raise DependencyUnavailable()
        finally:
            session.close()
        if response.status_code >= 500:
            raise DependencyUnavailable()
        if response.status_code != 200:
            raise AuthenticationFailed('Token rechazado')
        required = 'catalog:read' if request.method in ('GET', 'HEAD', 'OPTIONS') else 'catalog:write'
        if required not in claims['scope'].split():
            raise PermissionDenied('Permisos insuficientes')
        return Identity(claims), token

class ProductoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Producto
        fields = '__all__'

class ProductoViewSet(viewsets.ModelViewSet):
    queryset = Producto.objects.all().order_by('id')
    serializer_class = ProductoSerializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ['nombre', 'categoria', 'descripcion']
    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.query_params.get('categoria'):
            qs = qs.filter(categoria=self.request.query_params['categoria'])
        return qs

def live(request):
    return JsonResponse({'status': 'ok'})

def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
        cache.set('health_check', 'ok', timeout=5)
        if cache.get('health_check') != 'ok':
            raise RuntimeError('Cache unavailable')
        response = requests.get(os.environ['AUTH_URL'].rstrip('/') + '/health/', timeout=3)
        response.raise_for_status()
        return JsonResponse({'status': 'ok'})
    except Exception:
        return JsonResponse({'status': 'unavailable'}, status=503)
