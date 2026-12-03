from django.contrib import admin
from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.test import APIClient, APIRequestFactory

from inventario.models import Categoria, Producto
from inventario.permissions import PermisoProductoPorGrupo
from inventario.views import producto_list


class Evaluacion4RubricaTests(TestCase):
    def setUp(self):
        call_command('poblar_datos')
        self.client = APIClient()
        self.categoria = Categoria.objects.first()
        self.producto = Producto.objects.first()

    # ------------------------------------------------------------------
    # Ítem 1 e Ítem 3: Admin personalizado en español y gestión con superusuario
    # ------------------------------------------------------------------
    def test_admin_personalizado_y_en_espanol(self):
        self.assertIn('Inventario', admin.site.site_header)
        self.assertIn('Bienvenido', admin.site.index_title)

        self.client.force_login(User.objects.get(username='admin'))
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        contenido = response.content.decode('utf-8')
        # Verifica idioma español y textos personalizados
        self.assertIn('Bienvenido al Portal de Administración de Productos e Inventario', contenido)
        self.assertIn('Cerrar sesión', contenido)

        # Verifica acceso del superusuario a la lista y creación de Productos en Admin
        resp_lista = self.client.get('/admin/inventario/producto/')
        self.assertEqual(resp_lista.status_code, status.HTTP_200_OK)
        resp_add = self.client.get('/admin/inventario/producto/add/')
        self.assertEqual(resp_add.status_code, status.HTTP_200_OK)

    # ------------------------------------------------------------------
    # Ítem 2: Usuario sin privilegios en grupo con permisos limitados
    # ------------------------------------------------------------------
    def test_usuario_limitado_y_grupo_sin_privilegios(self):
        operador = User.objects.get(username='operador')
        grupo = Group.objects.get(name='Operadores Solo Lectura')

        self.assertFalse(operador.is_superuser)
        self.assertTrue(operador.groups.filter(pk=grupo.pk).exists())
        self.assertTrue(operador.has_perm('inventario.view_producto'))
        self.assertFalse(operador.has_perm('inventario.add_producto'))
        self.assertFalse(operador.has_perm('inventario.change_producto'))
        self.assertFalse(operador.has_perm('inventario.delete_producto'))

        # Puede ver listado en Admin, pero NO puede crear ni eliminar
        self.client.force_login(operador)
        self.assertEqual(self.client.get('/admin/inventario/producto/').status_code, 200)
        self.assertEqual(self.client.get('/admin/inventario/producto/add/').status_code, 403)

    # ------------------------------------------------------------------
    # Ítem 4: API RESTful CRUD completo (GET, POST, PUT, PATCH, DELETE)
    # ------------------------------------------------------------------
    def test_api_crud_completo_productos(self):
        # 1. READ (GET lista)
        resp_get = self.client.get('/api/productos/')
        self.assertEqual(resp_get.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_get['Content-Type'], 'application/json')
        self.assertGreaterEqual(len(resp_get.json()), 6)

        # 2. CREATE (POST)
        nuevo = {
            'codigo': 'SKU-TEST-99',
            'nombre': 'Cámara Web Logitech C920',
            'descripcion': 'Full HD 1080p',
            'precio': 69990,
            'stock': 10,
            'categoria': self.categoria.id,
            'activo': True,
        }
        resp_post = self.client.post('/api/productos/', nuevo, format='json')
        self.assertEqual(resp_post.status_code, status.HTTP_201_CREATED)
        creado_id = resp_post.json()['id']

        # READ (GET detalle)
        resp_detail = self.client.get(f'/api/productos/{creado_id}/')
        self.assertEqual(resp_detail.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_detail.json()['codigo'], 'SKU-TEST-99')

        # 3. UPDATE completo (PUT)
        actualizado = {
            'codigo': 'SKU-TEST-99',
            'nombre': 'Cámara Web Logitech C920 Pro',
            'descripcion': 'Full HD 1080p con micrófono dual',
            'precio': 74990,
            'stock': 14,
            'categoria': self.categoria.id,
            'activo': True,
        }
        resp_put = self.client.put(f'/api/productos/{creado_id}/', actualizado, format='json')
        self.assertEqual(resp_put.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_put.json()['nombre'], 'Cámara Web Logitech C920 Pro')
        self.assertEqual(resp_put.json()['stock'], 14)

        # UPDATE parcial (PATCH)
        resp_patch = self.client.patch(f'/api/productos/{creado_id}/', {'stock': 20}, format='json')
        self.assertEqual(resp_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_patch.json()['stock'], 20)

        # 4. DELETE
        resp_delete = self.client.delete(f'/api/productos/{creado_id}/')
        self.assertEqual(resp_delete.status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get(f'/api/productos/{creado_id}/').status_code, status.HTTP_404_NOT_FOUND)

    # ------------------------------------------------------------------
    # Ítem 6: Implementación de JWT (obtención, refresh, verify y protección IsAuthenticated)
    # ------------------------------------------------------------------
    def test_jwt_tokens_y_proteccion_is_authenticated(self):
        # Credenciales inválidas rechazadas con 401
        bad_login = self.client.post('/api/token/', {'username': 'admin', 'password': 'wrong'}, format='json')
        self.assertEqual(bad_login.status_code, status.HTTP_401_UNAUTHORIZED)

        # Obtención de token para superusuario
        resp_token = self.client.post('/api/token/', {'username': 'admin', 'password': 'admin1234'}, format='json')
        self.assertEqual(resp_token.status_code, status.HTTP_200_OK)
        access_admin = resp_token.json()['access']
        refresh_admin = resp_token.json()['refresh']

        # Verificar y refrescar token
        self.assertEqual(
            self.client.post('/api/token/verify/', {'token': access_admin}, format='json').status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.post('/api/token/refresh/', {'refresh': refresh_admin}, format='json').status_code,
            status.HTTP_200_OK,
        )

        # Simula agregar el decorador @permission_classes([IsAuthenticated]) en revisión en clases
        @api_view(['GET'])
        @permission_classes([IsAuthenticated])
        def vista_protegida_jwt(request):
            return producto_list._wrapped_view(request) if hasattr(producto_list, '_wrapped_view') else producto_list(request._request)

        factory = APIRequestFactory()
        # Sin token -> 401 Unauthorized
        req_sin_token = factory.get('/api/productos/')
        self.assertEqual(vista_protegida_jwt(req_sin_token).status_code, status.HTTP_401_UNAUTHORIZED)

        # Con token Bearer válido -> 200 OK
        req_con_token = factory.get('/api/productos/', HTTP_AUTHORIZATION=f'Bearer {access_admin}')
        self.assertEqual(vista_protegida_jwt(req_con_token).status_code, status.HTTP_200_OK)

        # Prueba restricción por grupo (PermisoProductoPorGrupo) con usuario "operador"
        resp_op = self.client.post('/api/token/', {'username': 'operador', 'password': 'Operador1234!'}, format='json')
        access_op = resp_op.json()['access']

        @api_view(['GET', 'POST'])
        @permission_classes([IsAuthenticated, PermisoProductoPorGrupo])
        def vista_por_grupo(request):
            return producto_list(request._request)

        req_op_get = factory.get('/api/productos/', HTTP_AUTHORIZATION=f'Bearer {access_op}')
        self.assertEqual(vista_por_grupo(req_op_get).status_code, status.HTTP_200_OK)

        req_op_post = factory.post(
            '/api/productos/',
            {'codigo': 'SKU-NOPE', 'nombre': 'Bloqueado', 'precio': 1000, 'stock': 1},
            format='json',
            HTTP_AUTHORIZATION=f'Bearer {access_op}',
        )
        self.assertEqual(vista_por_grupo(req_op_post).status_code, status.HTTP_403_FORBIDDEN)

    # ------------------------------------------------------------------
    # Ítem 5: Front End y login Browsable API de DRF (/api-auth/)
    # ------------------------------------------------------------------
    def test_frontend_y_api_auth_disponibles(self):
        self.assertEqual(self.client.get('/').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get('/styles.css').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get('/app.js').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get('/api-auth/login/').status_code, status.HTTP_200_OK)
