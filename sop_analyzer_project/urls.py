from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from datetime import datetime

@api_view(['GET'])
@permission_classes([AllowAny])
def api_root(request):
    """API root endpoint"""
    return Response({
        'message': 'SOP Analyzer API',
        'version': '2.0',
        'status': 'healthy',
        'authentication': 'JWT (JSON Web Tokens)',
        'endpoints': {
            'users': '/api/users/',
            'sop_analysis': '/api/sop/',
            'admin': '/admin/',
            'health': '/api/health/',
        },
        'documentation': 'https://github.com/yourusername/sop-analyzer'
    })

@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """Health check endpoint"""
    import django
    from django.db import connection
    
    try:
        # Test database connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        db_status = 'connected'
    except Exception as e:
        db_status = f'error: {str(e)}'
    
    return Response({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'django_version': django.get_version(),
        'database': db_status,
        'debug_mode': settings.DEBUG,
        'allowed_hosts': settings.ALLOWED_HOSTS,
        'cors_origins': getattr(settings, 'CORS_ALLOWED_ORIGINS', []),
    })

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # API Root
    path('api/', api_root, name='api-root'),
    
    # Health Check
    path('api/health/', health_check, name='health-check'),
    
    # API Endpoints
    path('api/users/', include('users.urls')),
    path('api/sop/', include('sop_analysis.urls')),  
    # path('api/stats/',include('sop_analysis.urls')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)