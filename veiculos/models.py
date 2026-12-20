from django.db import models


class Vaga(models.Model):
    TIPO_CHOICES = [
        ('comum', 'Comum'),
        ('coberta', 'Coberta'),
        ('preferencial', 'Preferencial'),
    ]

    numero = models.CharField(max_length=10, unique=True)
    setor = models.CharField(max_length=20)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    ocupada = models.BooleanField(default=False)

    class Meta:
        ordering = ['numero']

    def __str__(self):
        return f"Vaga {self.numero} - {self.setor}"


class Cliente(models.Model):
    nome = models.CharField(max_length=120)
    cpf = models.CharField(max_length=11, unique=True)
    telefone = models.CharField(max_length=15)
    mensalista = models.BooleanField(default=False)

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return f"{self.nome} ({self.cpf})"


class Tarifa(models.Model):
    TIPO_VEICULO_CHOICES = [
        ('carro', 'Carro'),
        ('moto', 'Moto'),
        ('caminhonete', 'Caminhonete'),
    ]

    tipo_veiculo = models.CharField(max_length=20, unique=True, choices=TIPO_VEICULO_CHOICES)
    valor_hora = models.DecimalField(max_digits=6, decimal_places=2)
    tolerancia_min = models.PositiveIntegerField()
    ativa = models.BooleanField(default=True)

    class Meta:
        ordering = ['tipo_veiculo']

    def __str__(self):
        return f"Tarifa {self.tipo_veiculo} - R$ {self.valor_hora}/h"


class Veiculo(models.Model):
    TIPO_CHOICES = [
        ('carro', 'Carro'),
        ('moto', 'Moto'),
        ('caminhonete', 'Caminhonete'),
    ]

    placa = models.CharField(max_length=10)
    modelo = models.CharField(max_length=50)
    cor = models.CharField(max_length=30)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='carro')
    vaga = models.ForeignKey(
        Vaga,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='veiculos',
    )
    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='veiculos',
    )
    tarifa = models.ForeignKey(
        Tarifa,
        on_delete=models.PROTECT,
        related_name='veiculos',
    )
    hora_entrada = models.DateTimeField(auto_now_add=True)
    hora_saida = models.DateTimeField(null=True, blank=True)
    valor_pago = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ['-hora_entrada']

    def __str__(self):
        return f"{self.placa} - {self.modelo}"
