from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Veiculo

URL = '/api/veiculos/'


class VeiculoBaseTest(APITestCase):
    """Base com helpers. Se o Veiculo ganhar uma chave estrangeira obrigatoria
    na Entrega 2, so estes dois metodos precisam ser ajustados."""

    def criar_veiculo(self, **extra):
        dados = {'placa': 'ABC1D23', 'modelo': 'Onix', 'cor': 'Prata', 'tipo': 'carro'}
        dados.update(extra)
        return Veiculo.objects.create(**dados)

    def payload(self, **extra):
        dados = {'placa': 'XYZ-9876', 'modelo': 'CG 160', 'cor': 'Vermelha', 'tipo': 'moto'}
        dados.update(extra)
        return dados

    def setUp(self):
        self.veiculo = self.criar_veiculo()
        self.url_detalhe = f'{URL}{self.veiculo.id}/'
        self.url_saida = f'{URL}{self.veiculo.id}/saida/'


class VeiculoCRUDTest(VeiculoBaseTest):
    """Os 6 verbos do CRUD e os status de sucesso."""

    def test_listar_retorna_200(self):
        resposta = self.client.get(URL)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resposta.data), 1)

    def test_criar_retorna_201(self):
        resposta = self.client.post(URL, self.payload(), format='json')
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Veiculo.objects.count(), 2)
        self.assertIsNone(resposta.data['hora_saida'])
        self.assertIsNone(resposta.data['valor_pago'])

    def test_detalhar_retorna_200(self):
        resposta = self.client.get(self.url_detalhe)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['placa'], 'ABC1D23')

    def test_put_retorna_200(self):
        dados = {'placa': 'ABC1D23', 'modelo': 'Onix Plus', 'cor': 'Preto', 'tipo': 'carro'}
        resposta = self.client.put(self.url_detalhe, dados, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['modelo'], 'Onix Plus')

    def test_patch_retorna_200(self):
        resposta = self.client.patch(self.url_detalhe, {'cor': 'Azul'}, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['cor'], 'Azul')

    def test_delete_retorna_204(self):
        resposta = self.client.delete(self.url_detalhe)
        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Veiculo.objects.filter(pk=self.veiculo.pk).exists())


class VeiculoErrosTest(VeiculoBaseTest):
    """Erros 400, 404 e 405 e as validacoes do serializer."""

    def test_id_inexistente_retorna_404(self):
        resposta = self.client.get(f'{URL}99999/')
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)

    def test_verbo_nao_permitido_retorna_405(self):
        resposta = self.client.put(URL, self.payload(), format='json')
        self.assertEqual(resposta.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_put_incompleto_retorna_400(self):
        resposta = self.client.put(self.url_detalhe, {'cor': 'Azul'}, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_placa_formato_invalido_retorna_400(self):
        resposta = self.client.post(URL, self.payload(placa='12345'), format='json')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('placa', resposta.data)

    def test_placa_minuscula_e_convertida(self):
        resposta = self.client.post(URL, self.payload(placa='def2g34'), format='json')
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data['placa'], 'DEF2G34')

    def test_placa_ja_no_patio_retorna_400(self):
        resposta = self.client.post(URL, self.payload(placa='ABC1D23'), format='json')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('placa', resposta.data)

    def test_mesma_placa_depois_da_saida_retorna_201(self):
        self.client.post(self.url_saida)
        resposta = self.client.post(URL, self.payload(placa='ABC1D23'), format='json')
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)


class VeiculoFiltroTest(VeiculoBaseTest):
    """Filtros ?tipo= e ?no_patio=."""

    def setUp(self):
        super().setUp()
        self.moto = self.criar_veiculo(placa='MOT1A23', modelo='CG 160', tipo='moto')

    def test_filtro_tipo(self):
        resposta = self.client.get(URL, {'tipo': 'moto'})
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resposta.data), 1)
        self.assertEqual(resposta.data[0]['tipo'], 'moto')

    def test_filtro_no_patio_true_e_false(self):
        self.client.post(self.url_saida)  # o carro sai, a moto fica

        no_patio = self.client.get(URL, {'no_patio': 'true'})
        self.assertEqual(len(no_patio.data), 1)
        self.assertEqual(no_patio.data[0]['placa'], 'MOT1A23')

        fora = self.client.get(URL, {'no_patio': 'false'})
        self.assertEqual(len(fora.data), 1)
        self.assertEqual(fora.data[0]['placa'], 'ABC1D23')


class VeiculoSaidaTest(VeiculoBaseTest):
    """Acao extra POST /api/veiculos/{id}/saida/ e a regra de cobranca."""

    def test_saida_calcula_horas_iniciadas(self):
        # 2h10min no patio = 3 horas iniciadas = R$ 15,00
        Veiculo.objects.filter(pk=self.veiculo.pk).update(
            hora_entrada=timezone.now() - timedelta(hours=2, minutes=10)
        )
        resposta = self.client.post(self.url_saida)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['valor_pago'], '15.00')
        self.assertIsNotNone(resposta.data['hora_saida'])

    def test_saida_cobra_minimo_de_uma_hora(self):
        resposta = self.client.post(self.url_saida)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['valor_pago'], '5.00')

    def test_saida_repetida_retorna_409(self):
        self.client.post(self.url_saida)
        resposta = self.client.post(self.url_saida)
        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)

    def test_saida_id_inexistente_retorna_404(self):
        resposta = self.client.post(f'{URL}99999/saida/')
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)


class ResumoTest(VeiculoBaseTest):
    """Rota auxiliar com @api_view."""

    def test_resumo_retorna_200(self):
        resposta = self.client.get(f'{URL}resumo/')
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['veiculos_no_patio'], 1)
        self.assertEqual(resposta.data['atendimentos_finalizados'], 0)

    def test_resumo_soma_faturamento(self):
        self.client.post(self.url_saida)  # R$ 5,00
        resposta = self.client.get(f'{URL}resumo/')
        self.assertEqual(resposta.data['total_faturado'], '5.00')

    def test_resumo_post_retorna_405(self):
        resposta = self.client.post(f'{URL}resumo/')
        self.assertEqual(resposta.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
