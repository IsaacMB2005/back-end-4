from django.contrib.auth.models import Group, Permission, User
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand

from inventario.models import Categoria, Producto


class Command(BaseCommand):
    help = (
        'Crea el superusuario, el grupo con permisos limitados, el usuario sin '
        'privilegios de superusuario y datos iniciales de categorías y productos.'
    )

    def handle(self, *args, **options):
        # 1. Superusuario (Ítem 1)
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@inventario.cl',
                'first_name': 'Administrador',
                'last_name': 'Sistema',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        admin_user.is_staff = True
        admin_user.is_superuser = True
        admin_user.set_password('admin1234')
        admin_user.save()
        estado_admin = 'creado' if created else 'actualizado'
        self.stdout.write(self.style.SUCCESS(f'Superusuario "admin" {estado_admin} (clave: admin1234).'))

        # 2. Grupo con permisos limitados — solo visualización (Ítem 2)
        grupo_limitado, _ = Group.objects.get_or_create(name='Operadores Solo Lectura')
        ct_producto = ContentType.objects.get_for_model(Producto)
        ct_categoria = ContentType.objects.get_for_model(Categoria)
        permisos_limitados = Permission.objects.filter(
            content_type__in=[ct_producto, ct_categoria],
            codename__in=['view_producto', 'view_categoria'],
        )
        grupo_limitado.permissions.set(permisos_limitados)
        self.stdout.write(
            self.style.SUCCESS(
                f'Grupo "{grupo_limitado.name}" configurado con permisos: '
                f'{list(permisos_limitados.values_list("codename", flat=True))}'
            )
        )

        # 3. Usuario sin privilegios de superusuario perteneciente al grupo limitado (Ítem 2)
        operador, op_created = User.objects.get_or_create(
            username='operador',
            defaults={
                'email': 'operador@inventario.cl',
                'first_name': 'Operador',
                'last_name': 'Consulta',
                'is_staff': True,  # Permite entrar al Admin para comprobar permisos limitados
                'is_superuser': False,
            },
        )
        operador.is_staff = True
        operador.is_superuser = False
        operador.set_password('Operador1234!')
        operador.save()
        operador.groups.set([grupo_limitado])
        estado_op = 'creado' if op_created else 'actualizado'
        self.stdout.write(
            self.style.SUCCESS(
                f'Usuario limitado "operador" {estado_op} (clave: Operador1234!, '
                f'is_superuser=False, grupo="{grupo_limitado.name}").'
            )
        )

        # 4. Categorías iniciales
        categorias_data = [
            ('Computación', 'Notebooks, monitores y equipos de escritorio.'),
            ('Periféricos', 'Teclados mecánicos, mouse ergonómicos y audífonos.'),
            ('Redes y Conectividad', 'Routers Wi-Fi 6, switches y cableado estructurado.'),
            ('Almacenamiento', 'Discos SSD NVMe, HDD externos y pendrives.'),
        ]
        categorias = {}
        for nombre, desc in categorias_data:
            cat, _ = Categoria.objects.get_or_create(
                nombre=nombre,
                defaults={'descripcion': desc},
            )
            categorias[nombre] = cat

        # 5. Productos iniciales
        productos_data = [
            {
                'codigo': 'SKU-1001',
                'nombre': 'Notebook ThinkPad E14 Gen 5',
                'descripcion': 'Procesador Intel Core i7, 16 GB RAM, 512 GB SSD NVMe, pantalla 14" FHD.',
                'precio': 849990,
                'stock': 12,
                'categoria': categorias['Computación'],
                'activo': True,
            },
            {
                'codigo': 'SKU-1002',
                'nombre': 'Monitor Dell UltraSharp 27" QHD',
                'descripcion': 'Panel IPS 2560x1440, USB-C con carga 90W y base ergonómica.',
                'precio': 389990,
                'stock': 8,
                'categoria': categorias['Computación'],
                'activo': True,
            },
            {
                'codigo': 'SKU-2001',
                'nombre': 'Teclado Mecánico Keychron K2',
                'descripcion': 'Switches Brown táctiles, Bluetooth 5.1 / USB-C, retroiluminación LED.',
                'precio': 94990,
                'stock': 24,
                'categoria': categorias['Periféricos'],
                'activo': True,
            },
            {
                'codigo': 'SKU-2002',
                'nombre': 'Mouse Logitech MX Master 3S',
                'descripcion': 'Sensor 8000 DPI, clics silenciosos, rueda electromagnética MagSpeed.',
                'precio': 109990,
                'stock': 15,
                'categoria': categorias['Periféricos'],
                'activo': True,
            },
            {
                'codigo': 'SKU-3001',
                'nombre': 'Router TP-Link Archer AX55 Wi-Fi 6',
                'descripcion': 'Doble banda AX3000, 4 antenas de alta ganancia, puertos Gigabit.',
                'precio': 79990,
                'stock': 5,
                'categoria': categorias['Redes y Conectividad'],
                'activo': True,
            },
            {
                'codigo': 'SKU-4001',
                'nombre': 'SSD Samsung 990 PRO 1TB NVMe',
                'descripcion': 'Interfaz PCIe 4.0 M.2 con lectura secuencial hasta 7450 MB/s.',
                'precio': 129990,
                'stock': 18,
                'categoria': categorias['Almacenamiento'],
                'activo': True,
            },
        ]

        creados = 0
        for item in productos_data:
            _, was_created = Producto.objects.get_or_create(
                codigo=item['codigo'],
                defaults=item,
            )
            if was_created:
                creados += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Datos iniciales listos: {Categoria.objects.count()} categorías y '
                f'{Producto.objects.count()} productos ({creados} nuevos).'
            )
        )
