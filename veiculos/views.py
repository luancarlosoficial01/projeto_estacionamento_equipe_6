import math
from decimal import Decimal
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from .models import Veiculo, Vaga, Cliente, Tarifa
from .serializers import VeiculoSerializer, VagaSerializer, ClienteSerializer, TarifaSerializer


class VeiculoViewSet(viewsets.ModelViewSet):
    serializer_class = VeiculoSerializer

    def get_queryset(self):
        queryset = Veiculo.objects.all()

        tipo = self.request.query_params.get('tipo')
        if tipo:
            queryset = queryset.filter(tipo__iexact=tipo)

        no_patio = self.request.query_params.get('no_patio')
        if no_patio is not None:
            if no_patio.lower() == 'true':
                queryset = queryset.filter(hora_saida__isnull=True)
            elif no_patio.lower() == 'false':
                queryset = queryset.filter(hora_saida__isnull=False)

        return queryset

    @action(detail=True, methods=['post'])
    def saida(self, request, pk=None):
        veiculo = self.get_object()

        if veiculo.hora_saida is not None:
            return Response(
                {"erro": "A saida deste veiculo ja foi registrada anteriormente."},
                status=status.HTTP_409_CONFLICT
            )

        agora = timezone.now()
        veiculo.hora_saida = agora

        duracao_segundos = (agora - veiculo.hora_entrada).total_seconds()
        horas_iniciadas = max(1, math.ceil(duracao_segundos / 3600))

        veiculo.valor_pago = Decimal(horas_iniciadas) * Decimal('5.00')
        veiculo.save()

        serializer = self.get_serializer(veiculo)
        return Response(serializer.data, status=status.HTTP_200_OK)


# Entrega 2: CRUD das novas tabelas
class VagaViewSet(viewsets.ModelViewSet):
    queryset = Vaga.objects.all()
    serializer_class = VagaSerializer


class ClienteViewSet(viewsets.ModelViewSet):
    queryset = Cliente.objects.all()
    serializer_class = ClienteSerializer


class TarifaViewSet(viewsets.ModelViewSet):
    queryset = Tarifa.objects.all()
    serializer_class = TarifaSerializer


@api_view(['GET'])
def resumo_estacionamento(request):
    no_patio = Veiculo.objects.filter(hora_saida__isnull=True).count()
    finalizados = Veiculo.objects.filter(hora_saida__isnull=False)
    total_faturado = sum((v.valor_pago or Decimal('0.00')) for v in finalizados)

    return Response({
        "veiculos_no_patio": no_patio,
        "atendimentos_finalizados": finalizados.count(),
        "total_faturado": f"{total_faturado:.2f}"
    }, status=status.HTTP_200_OK)
