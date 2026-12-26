from django.conf import settings
from django.db import models

class Producto(models.Model):
    # Sin propietario = catálogo común, visible para todos
    propietario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="productos",
        null=True,
        blank=True,
    )
    nombre = models.CharField(max_length=100, blank=True, null=True)  # Ahora opcional
    tipo = models.CharField(max_length=100, blank=True, null=True)
    categoria = models.CharField(max_length=100)

    # Campos específicos para SEMILLAS
    cultivo = models.CharField(max_length=100, blank=True, null=True)
    variedad = models.CharField(max_length=100, blank=True, null=True)
    dias_madurez = models.CharField(max_length=50, blank=True, null=True)

    def __str__(self):
        if self.categoria == "SEMILLAS":
            return f"{self.cultivo or 'Semilla sin cultivo'} - {self.variedad or 'Variedad desconocida'}"
        return self.nombre or "Producto sin nombre"