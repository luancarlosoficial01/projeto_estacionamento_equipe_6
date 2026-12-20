from django.contrib import admin
from .models import Veiculo, Vaga, Cliente, Tarifa


@admin.register(Vaga)
class VagaAdmin(admin.ModelAdmin):
    list_display = ('id', 'numero', 'setor', 'tipo', 'ocupada')
    list_filter = ('setor', 'tipo', 'ocupada')
    search_fields = ('numero', 'setor')


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('id', 'nome', 'cpf', 'telefone', 'mensalista')
    list_filter = ('mensalista',)
    search_fields = ('nome', 'cpf', 'telefone')


@admin.register(Tarifa)
class TarifaAdmin(admin.ModelAdmin):
    list_display = ('id', 'tipo_veiculo', 'valor_hora', 'tolerancia_min', 'ativa')
    list_filter = ('tipo_veiculo', 'ativa')
    search_fields = ('tipo_veiculo',)


@admin.register(Veiculo)
class VeiculoAdmin(admin.ModelAdmin):
    list_display = ('id', 'placa', 'modelo', 'tipo', 'vaga', 'cliente', 'tarifa', 'hora_entrada', 'hora_saida', 'valor_pago')
    list_filter = ('tipo', 'vaga', 'cliente', 'tarifa')
    search_fields = ('placa', 'modelo')
