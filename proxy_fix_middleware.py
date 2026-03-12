# proxy_fix_middleware.py
import logging

logger = logging.getLogger(__name__)


class ProxyHeaderFixMiddleware:
    """
    Fixes common proxy-related issues that cause CSRF verification failures.
    
    Issues this middleware solves:
    1. Duplicated Origin/Referer headers (common in LiteSpeed)
    2. Missing or incorrect X-Forwarded-* headers
    3. HTTPS detection behind proxy
    
    Usage:
        Add to MIDDLEWARE in settings.py as the FIRST middleware:
        
        MIDDLEWARE = [
            'proxy_fix_middleware.ProxyHeaderFixMiddleware',  # Must be first!
            'django.middleware.security.SecurityMiddleware',
            # ... rest of middleware
        ]
    """
    
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Fix 1: Remove duplicate Origin header (LiteSpeed issue)
        origin = request.META.get('HTTP_ORIGIN', '')
        if ',' in origin:
            fixed_origin = origin.split(',')[0].strip()
            request.META['HTTP_ORIGIN'] = fixed_origin
            logger.debug(f"Fixed duplicate Origin: {origin} -> {fixed_origin}")
        
        # Fix 2: Remove duplicate Referer header
        referer = request.META.get('HTTP_REFERER', '')
        if ',' in referer:
            fixed_referer = referer.split(',')[0].strip()
            request.META['HTTP_REFERER'] = fixed_referer
            logger.debug(f"Fixed duplicate Referer: {referer} -> {fixed_referer}")
        
        # Fix 3: Ensure X-Forwarded-Proto is set correctly
        if not request.META.get('HTTP_X_FORWARDED_PROTO'):
            if request.META.get('HTTP_X_FORWARDED_SSL') == 'on':
                request.META['HTTP_X_FORWARDED_PROTO'] = 'https'
            elif request.META.get('SERVER_PORT') == '443':
                request.META['HTTP_X_FORWARDED_PROTO'] = 'https'
        
        response = self.get_response(request)
        return response


class DebugCSRFMiddleware:
    """
    DEBUG ONLY - Use this to diagnose CSRF issues.
    Logs all relevant headers when CSRF verification fails.
    
    Usage:
        1. Add to MIDDLEWARE temporarily (above ProxyHeaderFixMiddleware):
           MIDDLEWARE = [
               'proxy_fix_middleware.DebugCSRFMiddleware',  # Temporary debug
               'proxy_fix_middleware.ProxyHeaderFixMiddleware',
               # ... rest of middleware
           ]
        
        2. Try to login and check logs: sudo journalctl -u your-service -f
        3. Remove this middleware once issue is identified
    """
    
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Only log POST requests to common login/form endpoints
        if request.method == 'POST' and any(path in request.path for path in ['/admin/login/', '/login/', '/accounts/login/']):
            logger.warning("=" * 80)
            logger.warning("CSRF DEBUG - Form Submission")
            logger.warning("=" * 80)
            logger.warning(f"Path: {request.path}")
            logger.warning(f"Method: {request.method}")
            logger.warning(f"Is Secure: {request.is_secure()}")
            logger.warning(f"HTTP_HOST: {request.META.get('HTTP_HOST')}")
            logger.warning(f"HTTP_ORIGIN: {request.META.get('HTTP_ORIGIN')}")
            logger.warning(f"HTTP_REFERER: {request.META.get('HTTP_REFERER')}")
            logger.warning(f"HTTP_X_FORWARDED_PROTO: {request.META.get('HTTP_X_FORWARDED_PROTO')}")
            logger.warning(f"HTTP_X_FORWARDED_HOST: {request.META.get('HTTP_X_FORWARDED_HOST')}")
            logger.warning(f"HTTP_X_FORWARDED_FOR: {request.META.get('HTTP_X_FORWARDED_FOR')}")
            logger.warning("=" * 80)
        
        response = self.get_response(request)
        return response
