from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Cliente, Tarifa, Vaga, Veiculo

URL = '/api/veiculos/'
URL_VAGAS = '/api/vagas/'
URL_CLIENTES = '/api/clientes/'
URL_TARIFAS = '/api/tarifas/'


class BaseTest(APITestCase):
    """Dados comuns a todos os testes.

    A tarifa do carro custa R$ 5,00 por hora, com 15 minutos de tolerancia.
    Como a tarifa e obrigatoria no Veiculo (PROTECT, sem null), todo veiculo
    criado aqui recebe uma.
    """

    def setUp(self):
        self.tarifa_carro = Tarifa.objects.create(
            tipo_veiculo='carro', valor_hora=Decimal('5.00'), tolerancia_min=15
        )
        self.tarifa_moto = Tarifa.objects.create(
            tipo_veiculo='moto', valor_hora=Decimal('3.00'), tolerancia_min=10
        )
        self.veiculo = self.criar_veiculo()
        self.url_detalhe = f'{URL}{self.veiculo.id}/'
        self.url_saida = f'{URL}{self.veiculo.id}/saida/'

    def criar_veiculo(self, **extra):
        dados = {
            'placa': 'ABC1D23', 'modelo': 'Onix', 'cor': 'Prata',
            'tipo': 'carro', 'tarifa': self.tarifa_carro,
        }
        dados.update(extra)
        return Veiculo.objects.create(**dados)

    def payload(self, **extra):
        dados = {
            'placa': 'XYZ1234', 'modelo': 'CG 160', 'cor': 'Vermelha',
            'tipo': 'moto', 'tarifa': self.tarifa_moto.id,
        }
        dados.update(extra)
        return dados

    def voltar_entrada(self, veiculo, **tempo):
        """Simula que o veiculo entrou ha algum tempo (hora_entrada e auto_now_add)."""
        Veiculo.objects.filter(pk=veiculo.pk).update(
            hora_entrada=timezone.now() - timedelta(**tempo)
        )


# ---------------------------------------------------------------------------
# Entrega 1: CRUD, erros, validacoes, filtros, saida e resumo
# ---------------------------------------------------------------------------

class VeiculoCRUDTest(BaseTest):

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
        dados = {
            'placa': 'ABC1D23', 'modelo': 'Onix Plus', 'cor': 'Preto',
            'tipo': 'carro', 'tarifa': self.tarifa_carro.id,
        }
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


class VeiculoErrosTest(BaseTest):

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

    def test_placa_e_padronizada(self):
        # minusculas viram maiusculas e o hifen e removido
        resposta = self.client.post(URL, self.payload(placa='def-1234'), format='json')
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data['placa'], 'DEF1234')

    def test_placa_ja_no_patio_retorna_400(self):
        resposta = self.client.post(URL, self.payload(placa='ABC1D23'), format='json')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('placa', resposta.data)

    def test_mesma_placa_depois_da_saida_retorna_201(self):
        self.client.post(self.url_saida)
        resposta = self.client.post(URL, self.payload(placa='ABC1D23'), format='json')
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)


class VeiculoFiltroTest(BaseTest):

    def setUp(self):
        super().setUp()
        self.moto = self.criar_veiculo(
            placa='MOT1A23', modelo='CG 160', tipo='moto', tarifa=self.tarifa_moto
        )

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


class VeiculoSaidaTest(BaseTest):

    def test_saida_cobra_horas_iniciadas_pela_tarifa(self):
        # 2h10min = 3 horas iniciadas x R$ 5,00 = R$ 15,00
        self.voltar_entrada(self.veiculo, hours=2, minutes=10)
        resposta = self.client.post(self.url_saida)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['valor_pago'], '15.00')
        self.assertIsNotNone(resposta.data['hora_saida'])

    def test_saida_usa_valor_da_tarifa_do_veiculo(self):
        # moto: 1h30min = 2 horas iniciadas x R$ 3,00 = R$ 6,00
        moto = self.criar_veiculo(placa='MOT1A23', tipo='moto', tarifa=self.tarifa_moto)
        self.voltar_entrada(moto, hours=1, minutes=30)
        resposta = self.client.post(f'{URL}{moto.id}/saida/')
        self.assertEqual(resposta.data['valor_pago'], '6.00')

    def test_saida_dentro_da_tolerancia_nao_paga(self):
        self.voltar_entrada(self.veiculo, minutes=10)  # tolerancia e 15 min
        resposta = self.client.post(self.url_saida)
        self.assertEqual(resposta.data['valor_pago'], '0.00')

    def test_saida_depois_da_tolerancia_cobra_uma_hora(self):
        self.voltar_entrada(self.veiculo, minutes=20)
        resposta = self.client.post(self.url_saida)
        self.assertEqual(resposta.data['valor_pago'], '5.00')

    def test_saida_repetida_retorna_409(self):
        self.client.post(self.url_saida)
        resposta = self.client.post(self.url_saida)
        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)

    def test_saida_id_inexistente_retorna_404(self):
        resposta = self.client.post(f'{URL}99999/saida/')
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)


class ResumoTest(BaseTest):

    def test_resumo_retorna_200(self):
        resposta = self.client.get(f'{URL}resumo/')
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['veiculos_no_patio'], 1)
        self.assertEqual(resposta.data['atendimentos_finalizados'], 0)

    def test_resumo_soma_faturamento(self):
        self.voltar_entrada(self.veiculo, hours=2, minutes=10)
        self.client.post(self.url_saida)  # R$ 15,00
        resposta = self.client.get(f'{URL}resumo/')
        self.assertEqual(resposta.data['total_faturado'], '15.00')

    def test_resumo_post_retorna_405(self):
        resposta = self.client.post(f'{URL}resumo/')
        self.assertEqual(resposta.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)


# ---------------------------------------------------------------------------
# Entrega 2: chaves estrangeiras no Veiculo
# ---------------------------------------------------------------------------

class VeiculoRelacionamentoTest(BaseTest):

    def test_veiculo_devolve_as_chaves_estrangeiras(self):
        resposta = self.client.get(self.url_detalhe)
        self.assertEqual(resposta.data['tarifa'], self.tarifa_carro.id)
        self.assertIsNone(resposta.data['vaga'])
        self.assertIsNone(resposta.data['cliente'])

    def test_tarifa_obrigatoria_retorna_400(self):
        dados = self.payload()
        del dados['tarifa']
        resposta = self.client.post(URL, dados, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('tarifa', resposta.data)

    def test_tarifa_inexistente_retorna_400(self):
        resposta = self.client.post(URL, self.payload(tarifa=99999), format='json')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Tarifa com id 99999', str(resposta.data['tarifa']))

    def test_vaga_inexistente_retorna_400(self):
        resposta = self.client.post(URL, self.payload(vaga=99999), format='json')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Vaga com id 99999', str(resposta.data['vaga']))

    def test_cliente_inexistente_retorna_400(self):
        resposta = self.client.post(URL, self.payload(cliente=99999), format='json')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Cliente com id 99999', str(resposta.data['cliente']))


class FiltroRelacionamentoTest(BaseTest):
    """Requisito da Entrega 2: filtro pelo relacionamento na listagem de veiculos.
    Depende do filtro ?tarifa= e ?cliente= no get_queryset do VeiculoViewSet."""

    def setUp(self):
        super().setUp()
        self.cliente = Cliente.objects.create(nome='Ana', cpf='12345678901', telefone='98999990000')
        self.moto = self.criar_veiculo(
            placa='MOT1A23', tipo='moto', tarifa=self.tarifa_moto, cliente=self.cliente
        )

    def test_filtro_por_tarifa(self):
        resposta = self.client.get(URL, {'tarifa': self.tarifa_moto.id})
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resposta.data), 1)
        self.assertEqual(resposta.data[0]['placa'], 'MOT1A23')

    def test_filtro_por_cliente(self):
        resposta = self.client.get(URL, {'cliente': self.cliente.id})
        self.assertEqual(len(resposta.data), 1)
        self.assertEqual(resposta.data[0]['cliente'], self.cliente.id)


# ---------------------------------------------------------------------------
# Entrega 2: novas entidades
# ---------------------------------------------------------------------------

class VagaTest(BaseTest):

    def setUp(self):
        super().setUp()
        self.vaga = Vaga.objects.create(numero='A01', setor='Terreo', tipo='comum')

    def test_criar_vaga_retorna_201(self):
        dados = {'numero': 'B02', 'setor': 'Subsolo', 'tipo': 'coberta'}
        resposta = self.client.post(URL_VAGAS, dados, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertFalse(resposta.data['ocupada'])

    def test_numero_repetido_retorna_400(self):
        dados = {'numero': 'A01', 'setor': 'Terreo', 'tipo': 'comum'}
        resposta = self.client.post(URL_VAGAS, dados, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('numero', resposta.data)

    def test_entrada_ocupa_a_vaga(self):
        resposta = self.client.post(URL, self.payload(vaga=self.vaga.id), format='json')
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.vaga.refresh_from_db()
        self.assertTrue(self.vaga.ocupada)

    def test_saida_libera_a_vaga(self):
        resposta = self.client.post(URL, self.payload(vaga=self.vaga.id), format='json')
        self.client.post(f"{URL}{resposta.data['id']}/saida/")
        self.vaga.refresh_from_db()
        self.assertFalse(self.vaga.ocupada)

    def test_filtro_vagas_livres(self):
        self.client.post(URL, self.payload(vaga=self.vaga.id), format='json')
        Vaga.objects.create(numero='A02', setor='Terreo', tipo='comum')
        resposta = self.client.get(URL_VAGAS, {'ocupada': 'false'})
        self.assertEqual(len(resposta.data), 1)
        self.assertEqual(resposta.data[0]['numero'], 'A02')

    def test_apagar_vaga_em_uso_deixa_veiculo_sem_vaga(self):
        # SET_NULL: o veiculo continua existindo, so perde a vaga
        veiculo = self.criar_veiculo(placa='VAG1A23', vaga=self.vaga)
        resposta = self.client.delete(f'{URL_VAGAS}{self.vaga.id}/')
        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)
        veiculo.refresh_from_db()
        self.assertIsNone(veiculo.vaga)


class ClienteTest(BaseTest):

    def setUp(self):
        super().setUp()
        self.cliente = Cliente.objects.create(nome='Ana', cpf='12345678901', telefone='98999990000')

    def test_criar_cliente_retorna_201(self):
        dados = {'nome': 'Bruno', 'cpf': '98765432100', 'telefone': '98988887777'}
        resposta = self.client.post(URL_CLIENTES, dados, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertFalse(resposta.data['mensalista'])

    def test_cpf_invalido_retorna_400(self):
        dados = {'nome': 'Bruno', 'cpf': '123.456.789', 'telefone': '98988887777'}
        resposta = self.client.post(URL_CLIENTES, dados, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('cpf', resposta.data)

    def test_cpf_repetido_retorna_400(self):
        dados = {'nome': 'Outra Ana', 'cpf': '12345678901', 'telefone': '98988887777'}
        resposta = self.client.post(URL_CLIENTES, dados, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('cpf', resposta.data)

    def test_mensalista_nao_paga(self):
        self.cliente.mensalista = True
        self.cliente.save()
        veiculo = self.criar_veiculo(placa='MEN1A23', cliente=self.cliente)
        self.voltar_entrada(veiculo, hours=3)
        resposta = self.client.post(f'{URL}{veiculo.id}/saida/')
        self.assertEqual(resposta.data['valor_pago'], '0.00')

    def test_apagar_cliente_deixa_veiculo_sem_cliente(self):
        # SET_NULL: o historico do veiculo nao se perde
        veiculo = self.criar_veiculo(placa='CLI1A23', cliente=self.cliente)
        resposta = self.client.delete(f'{URL_CLIENTES}{self.cliente.id}/')
        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)
        veiculo.refresh_from_db()
        self.assertIsNone(veiculo.cliente)


class TarifaTest(BaseTest):

    def test_criar_tarifa_retorna_201(self):
        dados = {'tipo_veiculo': 'caminhonete', 'valor_hora': '8.00', 'tolerancia_min': 15}
        resposta = self.client.post(URL_TARIFAS, dados, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertTrue(resposta.data['ativa'])

    def test_tipo_veiculo_repetido_retorna_400(self):
        dados = {'tipo_veiculo': 'carro', 'valor_hora': '6.00', 'tolerancia_min': 10}
        resposta = self.client.post(URL_TARIFAS, dados, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('tipo_veiculo', resposta.data)

    def test_apagar_tarifa_em_uso_retorna_409(self):
        # PROTECT: o veiculo do setUp usa a tarifa do carro
        resposta = self.client.delete(f'{URL_TARIFAS}{self.tarifa_carro.id}/')
        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)
        self.assertIn('erro', resposta.data)
        self.assertTrue(Tarifa.objects.filter(pk=self.tarifa_carro.pk).exists())

    def test_apagar_tarifa_sem_uso_retorna_204(self):
        livre = Tarifa.objects.create(
            tipo_veiculo='caminhonete', valor_hora=Decimal('8.00'), tolerancia_min=15
        )
        resposta = self.client.delete(f'{URL_TARIFAS}{livre.id}/')
        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)
