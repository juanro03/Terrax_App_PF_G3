"""Reglas de acceso compartidas por todas las apps.

- El administrador accede a todo.
- El productor accede solo a lo que cuelga de sus propios campos.
"""
from rest_framework import serializers
from rest_framework.permissions import SAFE_METHODS, BasePermission


def es_admin(user):
    return bool(user and user.is_authenticated and user.rol == "admin")


class EsAdmin(BasePermission):
    message = "Solo los administradores pueden realizar esta acción."

    def has_permission(self, request, view):
        return es_admin(request.user)


class EsAdminOSoloLectura(BasePermission):
    message = "Solo los administradores pueden realizar esta acción."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return es_admin(request.user)


def filtrar_por_propietario(queryset, user, ruta):
    """Limita el queryset a lo del usuario. `ruta` es el camino hasta el dueño,
    por ejemplo "lote__campo__propietario"."""
    if es_admin(user):
        return queryset
    return queryset.filter(**{ruta: user})


class ValidaPropietarioMixin:
    """Evita que un productor asocie registros a campos o lotes ajenos."""

    def _validar_propietario(self, objeto, propietario):
        user = self.context["request"].user
        if not es_admin(user) and propietario != user:
            raise serializers.ValidationError("No tiene acceso a este elemento.")
        return objeto

    def validate_lote(self, lote):
        return self._validar_propietario(lote, lote.campo.propietario)

    def validate_campo(self, campo):
        return self._validar_propietario(campo, campo.propietario)
