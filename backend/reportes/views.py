# reportes/views.py
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from .models import Reporte, Anotacion
from .serializers import ReporteSerializer, AnotacionSerializer

from usuarios.permissions import EsAdminOSoloLectura, filtrar_por_propietario
from lotes.models import Lote  # para validaciones / filtros

class ReporteViewSet(viewsets.ModelViewSet):
    queryset = Reporte.objects.all()
    serializer_class = ReporteSerializer
    permission_classes = [EsAdminOSoloLectura]

    def get_queryset(self):
        user = self.request.user
        if user.rol == 'admin':
            qs = Reporte.objects.all()
        else:
            qs = Reporte.objects.filter(productor=user)

        campo_id = self.request.query_params.get('campo')
        lote_id = self.request.query_params.get('lote')
        if campo_id:
            qs = qs.filter(campo_id=campo_id)
        if lote_id:
            qs = qs.filter(lote_id=lote_id)
        return qs

    def perform_create(self, serializer):
        campo = serializer.validated_data['campo']
        lote = serializer.validated_data['lote']
        productor = serializer.validated_data['productor']

        if campo.propietario != productor:
            raise ValidationError("El campo no pertenece al productor indicado.")
        if lote.campo != campo:
            raise ValidationError("El lote no pertenece al campo indicado.")
        serializer.save()


# ====== NUEVO: Anotaciones por LOTE ======
class LoteAnotacionViewSet(viewsets.ModelViewSet):
    """
    /api/lotes/<lote_pk>/anotaciones/
    """
    serializer_class = AnotacionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = filtrar_por_propietario(
            Anotacion.objects.select_related("lote", "lote__campo"),
            self.request.user,
            "lote__campo__propietario",
        )
        lote_pk = self.kwargs.get("lote_pk") or self.request.query_params.get("lote")
        if lote_pk:
            qs = qs.filter(lote_id=lote_pk)
        return qs

    def perform_create(self, serializer):
        lote_pk = self.kwargs.get("lote_pk") or self.request.data.get("lote")
        if not lote_pk:
            raise ValidationError("Debe indicar el lote.")
        try:
            filtrar_por_propietario(
                Lote.objects.all(), self.request.user, "campo__propietario"
            ).get(pk=lote_pk)
        except Lote.DoesNotExist:
            raise ValidationError("Lote inválido.")

        serializer.save(
            lote_id=lote_pk,
            creado_por=self.request.user
        )


# ====== COMPATIBILIDAD: /reportes/<id>/anotaciones/ ======
# (redirige a las anotaciones del LOTE de ese reporte)
class ReporteAnotacionProxyViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Mantiene la ruta vieja solo para lectura:
    /api/reportes/<reporte_pk>/anotaciones/
    """
    serializer_class = AnotacionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        rep_id = self.kwargs.get("reporte_pk")
        if not rep_id:
            return Anotacion.objects.none()
        try:
            reporte = filtrar_por_propietario(
                Reporte.objects.all(), self.request.user, "productor"
            ).get(pk=rep_id)
        except Reporte.DoesNotExist:
            return Anotacion.objects.none()
        return Anotacion.objects.filter(lote_id=reporte.lote_id)