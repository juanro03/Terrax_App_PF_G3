from rest_framework import serializers
from .models import AlertaClimatica, Lote  # o como se llame tu modelo
from .models import Siembra
from .models import Cosecha
from .models import Campania
import re
from usuarios.permissions import ValidaPropietarioMixin
from .models import Cobertura


class LoteSerializer(ValidaPropietarioMixin, serializers.ModelSerializer):
    class Meta:
        model = Lote
        fields = '__all__'  

class SiembraSerializer(ValidaPropietarioMixin, serializers.ModelSerializer):
    lote_nombre = serializers.CharField(source='lote.nombre', read_only=True)
    class Meta:
        model = Siembra
        fields = '__all__'

class CosechaSerializer(ValidaPropietarioMixin, serializers.ModelSerializer):
    class Meta:
        model = Cosecha
        fields = '__all__'

class CampaniaSerializer(ValidaPropietarioMixin, serializers.ModelSerializer):
    class Meta:
        model = Campania
        fields = '__all__'

class CoberturaSerializer(ValidaPropietarioMixin, serializers.ModelSerializer):
    class Meta:
        model = Cobertura
        fields = '__all__'

class AlertaClimaticaSerializer(serializers.ModelSerializer):
    lote_nombre = serializers.CharField(source="lote.nombre", read_only=True)

    class Meta:
        model = AlertaClimatica
        fields = "__all__"