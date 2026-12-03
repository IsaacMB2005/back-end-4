from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from django.views.static import serve
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

from inventario.views import frontend_index

urlpatterns = [
    # Front End principal y sus activos locales
    path('', frontend_index, name='frontend-index'),
    path('styles.css', serve, {'document_root': settings.BASE_DIR / 'frontend', 'path': 'styles.css'}),
    path('app.js', serve, {'document_root': settings.BASE_DIR / 'frontend', 'path': 'app.js'}),
    # Panel de administración en español
    path('admin/', admin.site.urls),
    # Endpoints de la API RESTful (CRUD de productos y categorías)
    path('api/', include('inventario.urls')),
    # Endpoints de autenticación JWT (SimpleJWT) y sesión DRF (Browsable API)
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    path('api-auth/', include('rest_framework.urls')),
]
