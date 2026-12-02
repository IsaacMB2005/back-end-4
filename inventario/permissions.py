from rest_framework.permissions import BasePermission


class PermisoProductoPorGrupo(BasePermission):
    """
    Valida permisos de modelo asignados al usuario o a su grupo en vistas @api_view.
    - GET/HEAD/OPTIONS: requiere inventario.view_producto
    - POST: requiere inventario.add_producto
    - PUT/PATCH: requiere inventario.change_producto
    - DELETE: requiere inventario.delete_producto
    """

    message = 'No tiene permisos suficientes en su grupo para realizar esta acción sobre productos.'

    METODO_A_PERMISO = {
        'GET': 'inventario.view_producto',
        'HEAD': 'inventario.view_producto',
        'OPTIONS': 'inventario.view_producto',
        'POST': 'inventario.add_producto',
        'PUT': 'inventario.change_producto',
        'PATCH': 'inventario.change_producto',
        'DELETE': 'inventario.delete_producto',
    }

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        permiso_requerido = self.METODO_A_PERMISO.get(request.method)
        if not permiso_requerido:
            return False
        return request.user.has_perm(permiso_requerido)


class PermisoCategoriaPorGrupo(BasePermission):
    """Valida permisos de modelo por grupo sobre Categoría."""

    message = 'No tiene permisos suficientes en su grupo para realizar esta acción sobre categorías.'

    METODO_A_PERMISO = {
        'GET': 'inventario.view_categoria',
        'HEAD': 'inventario.view_categoria',
        'OPTIONS': 'inventario.view_categoria',
        'POST': 'inventario.add_categoria',
        'PUT': 'inventario.change_categoria',
        'PATCH': 'inventario.change_categoria',
        'DELETE': 'inventario.delete_categoria',
    }

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        permiso_requerido = self.METODO_A_PERMISO.get(request.method)
        if not permiso_requerido:
            return False
        return request.user.has_perm(permiso_requerido)
