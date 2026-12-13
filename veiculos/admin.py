from django.contrib import admin
from .models import Veiculo, Cliente, Vaga, Tarifa

@admin.register(Veiculo)
class VeiculoAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'placa', 'modelo', 'tipo', 'cor', 'vaga',
          'cliente','tarifa', 'hora_entrada', 'hora_saida', 'valor_pago'
    )
    
    list_filter = ('tipo', 'hora_saida','tarifa')

    search_fields = ('placa', 'modelo', ' cliente__nome', 'vaga__numero')

    list_select_related = ('vaga', 'cliente', 'tarifa')