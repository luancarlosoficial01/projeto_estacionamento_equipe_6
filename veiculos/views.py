import math
from decimal import Decimal
from django.db.models import ProtectedError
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

    # Entrega 2: ao entrar, a vaga escolhida passa a ficar ocupada
    def perform_create(self, serializer):
        veiculo = serializer.save()
        if veiculo.vaga:
            veiculo.vaga.ocupada = True
            veiculo.vaga.save()

    # Entrega 2: se trocar de vaga, libera a antiga e ocupa a nova
    def perform_update(self, serializer):
        vaga_antiga = serializer.instance.vaga
        veiculo = serializer.save()
        if veiculo.hora_saida is None and veiculo.vaga != vaga_antiga:
            if vaga_antiga:
                vaga_antiga.ocupada = False
                vaga_antiga.save()
            if veiculo.vaga:
                veiculo.vaga.ocupada = True
                veiculo.vaga.save()

    # Entrega 2: se apagar um veículo que ainda está no pátio, libera a vaga
    def perform_destroy(self, instance):
        if instance.hora_saida is None and instance.vaga:
            instance.vaga.ocupada = False
            instance.vaga.save()
        instance.delete()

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

        # Entrega 2: o valor agora vem da tarifa do veículo
        tarifa = veiculo.tarifa
        duracao_segundos = (agora - veiculo.hora_entrada).total_seconds()
        minutos = duracao_segundos / 60

        if veiculo.cliente and veiculo.cliente.mensalista:
            veiculo.valor_pago = Decimal('0.00')          # mensalista não paga
        elif minutos <= tarifa.tolerancia_min:
            veiculo.valor_pago = Decimal('0.00')          # saiu dentro da tolerância
        else:
            horas_iniciadas = max(1, math.ceil(duracao_segundos / 3600))
            veiculo.valor_pago = Decimal(horas_iniciadas) * tarifa.valor_hora

        veiculo.save()

        # Entrega 2: a vaga fica livre de novo
        if veiculo.vaga:
            veiculo.vaga.ocupada = False
            veiculo.vaga.save()

        serializer = self.get_serializer(veiculo)
        return Response(serializer.data, status=status.HTTP_200_OK)


class VagaViewSet(viewsets.ModelViewSet):
    serializer_class = VagaSerializer

    # Filtro: ?ocupada=false mostra só as vagas livres
    def get_queryset(self):
        queryset = Vaga.objects.all()
        ocupada = self.request.query_params.get('ocupada')
        if ocupada is not None:
            if ocupada.lower() == 'true':
                queryset = queryset.filter(ocupada=True)
            elif ocupada.lower() == 'false':
                queryset = queryset.filter(ocupada=False)
        return queryset


class ClienteViewSet(viewsets.ModelViewSet):
    queryset = Cliente.objects.all()
    serializer_class = ClienteSerializer


class TarifaViewSet(viewsets.ModelViewSet):
    queryset = Tarifa.objects.all()
    serializer_class = TarifaSerializer

    # Tarifa usa PROTECT: não pode apagar se algum veículo usa ela
    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"erro": "Esta tarifa está sendo usada por veículos e não pode ser apagada. Desative ela (ativa=false)."},
                status=status.HTTP_409_CONFLICT
            )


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
