import math
from decimal import Decimal
from django.db.models import Sum
from django.db.models.deletion import ProtectedError
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Veiculo, Vaga, Cliente, Tarifa
from .serializers import VeiculoSerializer, VagaSerializer, ClienteSerializer, TarifaSerializer


class VagaViewSet(viewsets.ModelViewSet):
    queryset = Vaga.objects.all()
    serializer_class = VagaSerializer


class ClienteViewSet(viewsets.ModelViewSet):
    queryset = Cliente.objects.all()
    serializer_class = ClienteSerializer


class TarifaViewSet(viewsets.ModelViewSet):
    queryset = Tarifa.objects.all()
    serializer_class = TarifaSerializer

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "Não é possível excluir esta tarifa pois existem veículos vinculados a ela."},
                status=status.HTTP_409_CONFLICT,
            )


class VeiculoViewSet(viewsets.ModelViewSet):
    queryset = Veiculo.objects.all()
    serializer_class = VeiculoSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        tipo = self.request.query_params.get('tipo')
        no_patio = self.request.query_params.get('no_patio')
        vaga_id = self.request.query_params.get('vaga')
        cliente_id = self.request.query_params.get('cliente')
        tarifa_id = self.request.query_params.get('tarifa')

        if tipo:
            queryset = queryset.filter(tipo=tipo)
        if no_patio is not None:
            if no_patio.lower() in ('true', '1', 'sim'):
                queryset = queryset.filter(hora_saida__isnull=True)
            elif no_patio.lower() in ('false', '0', 'nao', 'não'):
                queryset = queryset.filter(hora_saida__isnull=False)
        if vaga_id:
            queryset = queryset.filter(vaga_id=vaga_id)
        if cliente_id:
            queryset = queryset.filter(cliente_id=cliente_id)
        if tarifa_id:
            queryset = queryset.filter(tarifa_id=tarifa_id)

        return queryset

    @action(detail=True, methods=['post'])
    def saida(self, request, pk=None):
        veiculo = self.get_object()
        if veiculo.hora_saida is not None:
            return Response(
                {"detail": "Saída já registrada para este veículo."},
                status=status.HTTP_409_CONFLICT,
            )

        veiculo.hora_saida = timezone.now()
        minutos = (veiculo.hora_saida - veiculo.hora_entrada).total_seconds() / 60

        if minutos <= veiculo.tarifa.tolerancia_min:
            veiculo.valor_pago = Decimal('0.00')
        else:
            horas_cobradas = math.ceil(minutos / 60)
            veiculo.valor_pago = Decimal(horas_cobradas) * veiculo.tarifa.valor_hora

        veiculo.save()
        serializer = self.get_serializer(veiculo)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def resumo(self, request):
        total_registros = Veiculo.objects.count()
        no_patio = Veiculo.objects.filter(hora_saida__isnull=True).count()
        finalizados = Veiculo.objects.filter(hora_saida__isnull=False).count()
        faturamento_total = Veiculo.objects.aggregate(
            total=Coalesce(Sum('valor_pago'), Decimal('0.00'))
        )['total']

        return Response(
            {
                "total_registros": total_registros,
                "no_patio": no_patio,
                "finalizados": finalizados,
                "faturamento_total": faturamento_total,
            },
            status=status.HTTP_200_OK,
        )
