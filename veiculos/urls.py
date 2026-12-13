from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import VeiculoViewSet, VagaViewSet, ClienteViewSet, TarifaViewSet, resumo_estacionamento

router = DefaultRouter()
router.register(r'veiculos', VeiculoViewSet, basename='veiculo')
router.register(r'vagas', VagaViewSet, basename='vaga')
router.register(r'clientes', ClienteViewSet, basename='cliente')
router.register(r'tarifas', TarifaViewSet, basename='tarifa')

urlpatterns = [
    path('veiculos/resumo/', resumo_estacionamento, name='veiculos-resumo'),
    path('', include(router.urls)),
]

