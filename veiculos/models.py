from django.db import models

class Vaga(models.Model):
    TIPOS_VAGA = [
        ('comum', 'Comum'),
        ('coberta', 'Coberta'),
        ('preferencial', 'Preferencial'),
    ]

    numero = models.CharField(max_length=10, unique=True)
    setor = models.CharField(max_length=20)
    tipo = models.CharField(max_length=15, choices=TIPOS_VAGA)
    ocupada = models.BooleanField(default=False)

    class Meta:
        ordering = ['numero']
        verbose_name = 'Vaga'
        verbose_name_plural = 'Vagas'

    def __str__(self):
        return f"Vaga {self.numero} - {self.setor}"

class Cliente(models.Model):
    nome = models.CharField(max_length=120)
    cpf = models.CharField(max_length=11, unique=True)
    telefone = models.CharField(max_length=15)
    mensalista = models.BooleanField(default=False)

    class Meta:
        ordering = ['nome']
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'

    def __str__(self):
        return self.nome


class Veiculo(models.Model):
    TIPOS_VEICULO = [
        ('carro', 'Carro'),
        ('moto', 'Moto'),
        ('caminhonete', 'Caminhonete'),
    ]

    placa = models.CharField(max_length=8)
    modelo = models.CharField(max_length=100)
    cor = models.CharField(max_length=30)
    tipo = models.CharField(max_length=15, choices=TIPOS_VEICULO, default='carro')
    hora_entrada = models.DateTimeField(auto_now_add=True)
    hora_saida = models.DateTimeField(null=True, blank=True)
    valor_pago = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ['-hora_entrada']
        verbose_name = 'Veiculo'
        verbose_name_plural = 'Veiculos'

    def __str__(self):
        status = "No patio" if self.hora_saida is None else f"Saiu (R$ {self.valor_pago})"
        return f"{self.placa} - {self.modelo} ({status})"