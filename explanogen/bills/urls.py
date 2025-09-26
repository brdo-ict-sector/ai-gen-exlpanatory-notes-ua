# bills/urls.py
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter
from .views import (
    BillViewSet, ExplanatoryNoteViewSet, ParagraphRegenerateView,
    DocumentExportView, HealthCheckView, HomeView
)

# Create router for viewsets
router = DefaultRouter()
router.register(r'bills', BillViewSet, basename='bills')
router.register(r'explanatory-notes', ExplanatoryNoteViewSet, basename='explanatory-notes')

urlpatterns = [
    # Home page
    path('', HomeView.as_view(), name='home'),
    
    # Include router URLs
    path('api/', include(router.urls)),
    
    # Custom API endpoints
    path('api/regenerate-paragraph/', ParagraphRegenerateView.as_view(), name='regenerate-paragraph'),
    path('api/export-document/', DocumentExportView.as_view(), name='export-document'),
    path('api/health/', HealthCheckView.as_view(), name='health-check'),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)