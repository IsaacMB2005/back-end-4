from django.contrib import admin
from .models import Categoria, Producto

# Personalización del panel de administración (Ítem 1 e Ítem 3 de la rúbrica)
admin.site.site_header = 'Sistema de Gestión de Inventario — Panel Administrativo'
admin.site.site_title = 'Admin Inventario | INACAP'
admin.site.index_title = 'Bienvenido al Portal de Administración de Productos e Inventario'


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'descripcion', 'cantidad_productos', 'creado_en')
    search_fields = ('nombre', 'descripcion')
    ordering = ('nombre',)

    @admin.display(description='Cantidad de productos')
    def cantidad_productos(self, obj):
        return obj.productos.count()


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'codigo',
        'nombre',
        'categoria',
        'precio',
        'stock',
        'activo',
        'actualizado_en',
    )
    list_filter = ('activo', 'categoria', 'creado_en')
    search_fields = ('codigo', 'nombre', 'descripcion')
    list_editable = ('precio', 'stock', 'activo')
    ordering = ('-creado_en',)
    list_per_page = 20
    fieldsets = (
        ('Información general', {
            'fields': ('codigo', 'nombre', 'descripcion', 'categoria'),
        }),
        ('Inventario y precio', {
            'fields': ('precio', 'stock', 'activo'),
        }),
    )
