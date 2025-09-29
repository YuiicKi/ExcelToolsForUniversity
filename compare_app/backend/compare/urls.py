from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'excel-files', views.ExcelFileViewSet)
router.register(r'comparison-results', views.ComparisonResultViewSet)
router.register(r'template-fill', views.TemplateFillViewSet, basename='template-fill')
router.register(r'gpa-calculate', views.GpaCalculateViewSet, basename='gpa-calculate')

urlpatterns = [
    path('', include(router.urls)),
]
