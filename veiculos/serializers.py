import re
from rest_framework import serializers
from .models import Veiculo, Vaga, Cliente, Tarifa


class VagaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vaga
        fields = ['id', 'numero', 'setor', 'tipo', 'ocupada']
        read_only_fields = ['id']


class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = ['id', 'nome', 'cpf', 'telefone', 'mensalista']
        read_only_fields = ['id']

    def validate_cpf(self, value):
        if not value.isdigit() or len(value) != 11:
            raise serializers.ValidationError("O CPF deve conter exatamente 11 dígitos numéricos.")
        return value


class TarifaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tarifa
        fields = ['id', 'tipo_veiculo', 'valor_hora', 'tolerancia_min', 'ativa']
        read_only_fields = ['id']


class VeiculoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Veiculo
        fields = [
            'id',
            'placa',
            'modelo',
            'cor',
            'tipo',
            'vaga',
            'cliente',
            'tarifa',
            'hora_entrada',
            'hora_saida',
            'valor_pago',
        ]
        read_only_fields = ['id', 'hora_entrada', 'hora_saida', 'valor_pago']
        extra_kwargs = {
            'vaga': {'error_messages': {'does_not_exist': 'Vaga com id {pk_value} não encontrada.'}},
            'cliente': {'error_messages': {'does_not_exist': 'Cliente com id {pk_value} não encontrado.'}},
            'tarifa': {'error_messages': {'does_not_exist': 'Tarifa com id {pk_value} não encontrada.'}},
        }

    def validate_placa(self, value):
        placa_limpa = value.strip().upper().replace('-', '')
        padrao = r'^[A-Z]{3}[0-9][A-Z0-9][0-9]{2}$'
        if not re.match(padrao, placa_limpa):
            raise serializers.ValidationError("Placa inválida. Use o formato ABC1234 ou ABC1D23.")
        return placa_limpa

    def validate(self, attrs):
        placa = attrs.get('placa')
        if placa and self.instance is None:
            em_aberto = Veiculo.objects.filter(placa=placa, hora_saida__isnull=True).exists()
            if em_aberto:
                raise serializers.ValidationError(
                    {"placa": "Já existe um veículo com esta placa no pátio sem saída registrada."}
                )
        return attrs
