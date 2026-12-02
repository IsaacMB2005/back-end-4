from django.urls import path
from . import views

urlpatterns = [
    path('', views.api_overview, name='api-overview'),
    path('perfil/', views.usuario_actual, name='usuario-actual'),
    path('productos/', views.producto_list, name='producto-list'),
    path('productos/<int:pk>/', views.producto_detail, name='producto-detail'),
    path('categorias/', views.categoria_list, name='categoria-list'),
    path('categorias/<int:pk>/', views.categoria_detail, name='categoria-detail'),
]
