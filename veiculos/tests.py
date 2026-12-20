from datetime import timedelta
from decimal import Decimal
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from .models import Veiculo, Vaga, Cliente, Tarifa


class EstacionamentoAPITests(APITestCase):
    def setUp(self):
        self.vaga = Vaga.objects.create(
            numero="A01",
            setor="Setor A",
            tipo="comum",
            ocupada=False,
        )
        self.cliente = Cliente.objects.create(
            nome="Maria Silva",
            cpf="12345678901",
            telefone="98999990000",
            mensalista=True,
        )
        self.tarifa = Tarifa.objects.create(
            tipo_veiculo="carro",
            valor_hora=Decimal("8.00"),
            tolerancia_min=15,
            ativa=True,
        )
        self.veiculo = Veiculo.objects.create(
            placa="ABC1D23",
            modelo="Onix",
            cor="Branco",
            tipo="carro",
            vaga=self.vaga,
            cliente=self.cliente,
            tarifa=self.tarifa,
        )

    def test_criar_veiculo_com_relacionamentos(self):
        url = reverse('veiculo-list')
        payload = {
            "placa": "XYZ9K88",
            "modelo": "Civic",
            "cor": "Preto",
            "tipo": "carro",
            "vaga": self.vaga.id,
            "cliente": self.cliente.id,
            "tarifa": self.tarifa.id,
        }
        response = self.client.post(url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['tarifa'], self.tarifa.id)

    def test_criar_veiculo_tarifa_inexistente_retorna_400(self):
        url = reverse('veiculo-list')
        payload = {
            "placa": "XYZ9K88",
            "modelo": "Civic",
            "cor": "Preto",
            "tipo": "carro",
            "tarifa": 9999,
        }
        response = self.client.post(url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_filtrar_veiculos_por_tarifa(self):
        url = reverse('veiculo-list')
        response = self.client.get(url, {'tarifa': self.tarifa.id})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_registrar_saida_calcula_valor_pela_tarifa(self):
        Veiculo.objects.filter(pk=self.veiculo.pk).update(
            hora_entrada=timezone.now() - timedelta(minutes=70)
        )
        url = reverse('veiculo-saida', kwargs={'pk': self.veiculo.pk})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(response.data['valor_pago']), Decimal("16.00"))

        repetida = self.client.post(url)
        self.assertEqual(repetida.status_code, status.HTTP_409_CONFLICT)

    def test_excluir_tarifa_em_uso_retorna_409(self):
        url = reverse('tarifa-detail', kwargs={'pk': self.tarifa.pk})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_criar_cliente_cpf_invalido_retorna_400(self):
        url = reverse('cliente-list')
        payload = {
            "nome": "João Souza",
            "cpf": "123",
            "telefone": "98988887777",
            "mensalista": False,
        }
        response = self.client.post(url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
