from django.db.models import Q
from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied

from usuarios.permissions import es_admin
from .models import Producto
from .serializers import ProductoSerializer


class ProductoViewSet(viewsets.ModelViewSet):
    """
    Cada productor ve sus productos y el catálogo común (sin propietario).
    El catálogo común solo lo modifica un administrador.
    """
    serializer_class = ProductoSerializer
    queryset = Producto.objects.all()

    def get_queryset(self):
        user = self.request.user
        queryset = Producto.objects.all()
        if not es_admin(user):
            queryset = queryset.filter(Q(propietario=user) | Q(propietario__isnull=True))

        categoria = self.request.query_params.get("categoria")
        if categoria:
            queryset = queryset.filter(categoria=categoria.upper())
        return queryset

    def perform_create(self, serializer):
        user = self.request.user
        serializer.save(propietario=None if es_admin(user) else user)

    def perform_update(self, serializer):
        self._verificar_propietario(serializer.instance)
        serializer.save()

    def perform_destroy(self, instance):
        self._verificar_propietario(instance)
        instance.delete()

    def _verificar_propietario(self, producto):
        user = self.request.user
        if not es_admin(user) and producto.propietario_id != user.pk:
            raise PermissionDenied("Este producto es del catálogo común.")
