from django.db.models import Q
from django.shortcuts import render
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes  # noqa: F401
from rest_framework.permissions import IsAuthenticated  # noqa: F401
from rest_framework.response import Response

from .models import Categoria, Producto
from .permissions import PermisoCategoriaPorGrupo, PermisoProductoPorGrupo  # noqa: F401
from .serializer import CategoriaSerializer, ProductoSerializer


def frontend_index(request):
    """Renderiza la interfaz Front End que consume la API REST."""
    return render(request, 'index.html')


@api_view(['GET'])
def api_overview(request):
    """Resumen en JSON de todos los endpoints disponibles de la API."""
    endpoints = {
        'mensaje': 'API RESTful de Gestión de Inventario — Evaluación Sumativa N° 04',
        'autenticacion_jwt': {
            'obtener_token (POST)': '/api/token/',
            'refrescar_token (POST)': '/api/token/refresh/',
            'verificar_token (POST)': '/api/token/verify/',
            'perfil_usuario (GET)': '/api/perfil/',
        },
        'productos': {
            'listar_y_crear (GET, POST)': '/api/productos/',
            'detalle_actualizar_eliminar (GET, PUT, PATCH, DELETE)': '/api/productos/<id>/',
        },
        'categorias': {
            'listar_y_crear (GET, POST)': '/api/categorias/',
            'detalle_actualizar_eliminar (GET, PUT, PATCH, DELETE)': '/api/categorias/<id>/',
        },
    }
    return Response(endpoints, status=status.HTTP_200_OK)


@api_view(['GET'])
def usuario_actual(request):
    """Retorna la información del usuario autenticado vía JWT (útil para el Front End)."""
    if not request.user or not request.user.is_authenticated:
        return Response(
            {'autenticado': False, 'detalle': 'Sin token JWT activo.'},
            status=status.HTTP_200_OK,
        )
    return Response(
        {
            'autenticado': True,
            'username': request.user.username,
            'nombre_completo': request.user.get_full_name() or request.user.username,
            'es_superusuario': request.user.is_superuser,
            'grupos': list(request.user.groups.values_list('name', flat=True)),
            'permisos': sorted(list(request.user.get_all_permissions())),
        },
        status=status.HTTP_200_OK,
    )


# ==============================================================================
# CRUD DE PRODUCTOS (GET, POST, PUT, PATCH, DELETE)
# Nota según pauta (punto 4.2): No se decoran las vistas inicialmente con
# IsAuthenticated; en la revisión en clases basta con descomentar la línea
# @permission_classes([IsAuthenticated]) para exigir token JWT válido.
# ==============================================================================

@api_view(['GET', 'POST'])
# @permission_classes([IsAuthenticated])  # Descomentar en revisión en clases para exigir JWT
# @permission_classes([IsAuthenticated, PermisoProductoPorGrupo])  # Opcional: restringir por grupo
def producto_list(request):
    """
    GET: Lista todos los productos (soporta filtros opcionales ?search= y ?categoria=).
    POST: Crea un nuevo producto.
    """
    if request.method == 'GET':
        productos = Producto.objects.select_related('categoria').all()

        search = request.query_params.get('search', '').strip()
        if search:
            productos = productos.filter(
                Q(nombre__icontains=search)
                | Q(codigo__icontains=search)
                | Q(descripcion__icontains=search)
            )

        categoria_id = request.query_params.get('categoria', '').strip()
        if categoria_id.isdigit():
            productos = productos.filter(categoria_id=int(categoria_id))

        serializer = ProductoSerializer(productos, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    if request.method == 'POST':
        serializer = ProductoSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
# @permission_classes([IsAuthenticated])  # Descomentar en revisión en clases para exigir JWT
# @permission_classes([IsAuthenticated, PermisoProductoPorGrupo])  # Opcional: restringir por grupo
def producto_detail(request, pk):
    """
    GET: Obtiene el detalle de un producto por ID.
    PUT: Actualiza todos los campos de un producto.
    PATCH: Actualiza parcialmente un producto.
    DELETE: Elimina un producto.
    """
    try:
        producto = Producto.objects.select_related('categoria').get(pk=pk)
    except Producto.DoesNotExist:
        return Response(
            {'error': f'No se encontró el producto con id {pk}.'},
            status=status.HTTP_404_NOT_FOUND,
        )

    if request.method == 'GET':
        serializer = ProductoSerializer(producto)
        return Response(serializer.data, status=status.HTTP_200_OK)

    if request.method == 'PUT':
        serializer = ProductoSerializer(producto, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    if request.method == 'PATCH':
        serializer = ProductoSerializer(producto, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    if request.method == 'DELETE':
        producto_nombre = producto.nombre
        producto.delete()
        return Response(
            {
                'mensaje': f'Producto "{producto_nombre}" eliminado correctamente.',
                'id': pk,
            },
            status=status.HTTP_200_OK,
        )


# ==============================================================================
# CRUD DE CATEGORÍAS (GET, POST, PUT, PATCH, DELETE)
# ==============================================================================

@api_view(['GET', 'POST'])
# @permission_classes([IsAuthenticated])  # Descomentar en revisión en clases para exigir JWT
# @permission_classes([IsAuthenticated, PermisoCategoriaPorGrupo])  # Opcional: restringir por grupo
def categoria_list(request):
    """GET: Lista todas las categorías. POST: Crea una nueva categoría."""
    if request.method == 'GET':
        categorias = Categoria.objects.all()
        serializer = CategoriaSerializer(categorias, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    if request.method == 'POST':
        serializer = CategoriaSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
# @permission_classes([IsAuthenticated])  # Descomentar en revisión en clases para exigir JWT
# @permission_classes([IsAuthenticated, PermisoCategoriaPorGrupo])  # Opcional: restringir por grupo
def categoria_detail(request, pk):
    """GET, PUT, PATCH y DELETE de una categoría por ID."""
    try:
        categoria = Categoria.objects.get(pk=pk)
    except Categoria.DoesNotExist:
        return Response(
            {'error': f'No se encontró la categoría con id {pk}.'},
            status=status.HTTP_404_NOT_FOUND,
        )

    if request.method == 'GET':
        serializer = CategoriaSerializer(categoria)
        return Response(serializer.data, status=status.HTTP_200_OK)

    if request.method == 'PUT':
        serializer = CategoriaSerializer(categoria, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    if request.method == 'PATCH':
        serializer = CategoriaSerializer(categoria, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    if request.method == 'DELETE':
        categoria_nombre = categoria.nombre
        categoria.delete()
        return Response(
            {
                'mensaje': f'Categoría "{categoria_nombre}" eliminada correctamente.',
                'id': pk,
            },
            status=status.HTTP_200_OK,
        )
