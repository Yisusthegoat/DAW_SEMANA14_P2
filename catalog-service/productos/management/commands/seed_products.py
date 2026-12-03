from django.core.management.base import BaseCommand
from productos.models import Producto

class Command(BaseCommand):
    def handle(self, *args, **options):
        for i in range(1, 21):
            Producto.objects.get_or_create(nombre=f'Producto de laboratorio {i:02}', defaults={'categoria': ['Libros', 'Tecnología', 'Hogar', 'Oficina'][i % 4], 'descripcion': 'Producto de prueba', 'precio': i * 10, 'stock': i})
        self.stdout.write('Productos de laboratorio disponibles')
