from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from .serializers import UserRegistrationSerializer, UserProfileSerializer, UserUpdateSerializer
from .models import User
import logging

logger = logging.getLogger(__name__)


class UserRegistrationView(APIView):
    """
    User registration endpoint
    POST: Register new user and return JWT tokens
    """
    permission_classes = [AllowAny]
    authentication_classes = []
    
    def post(self, request):
        """Register new user"""
        serializer = UserRegistrationSerializer(data=request.data)
        
        if serializer.is_valid():
            user = serializer.save()
            
            # Generate JWT tokens for the new user
            refresh = RefreshToken.for_user(user)
            access_token = str(refresh.access_token)
            refresh_token = str(refresh)
            
            logger.info(f"New user registered: {user.username}")
            
            return Response({
                'success': True,
                'message': 'User registered successfully',
                'data': {
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'full_name': user.get_full_name(),
                        'first_name': user.first_name,
                        'last_name': user.last_name,
                    },
                    'tokens': {
                        'access': access_token,
                        'refresh': refresh_token,
                    }
                }
            }, status=status.HTTP_201_CREATED)
        
        logger.warning(f"Registration failed: {serializer.errors}")
        return Response({
            'success': False,
            'error': {
                'message': 'Validation failed',
                'details': serializer.errors
            }
        }, status=status.HTTP_400_BAD_REQUEST)


class UserLoginView(APIView):
    """
    User login endpoint
    POST: Authenticate and return JWT tokens
    """
    permission_classes = [AllowAny]
    authentication_classes = []
    
    def post(self, request):
        """Login user with username/email and password"""
        username = request.data.get('username')
        password = request.data.get('password')
        
        if not username or not password:
            return Response({
                'success': False,
                'error': {
                    'message': 'Username and password are required'
                }
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Try to get user by email if username looks like an email
        if '@' in username:
            try:
                user_obj = User.objects.get(email=username)
                username = user_obj.username
            except User.DoesNotExist:
                pass
        
        # Authenticate user
        user = authenticate(username=username, password=password)
        
        if user is not None:
            # Generate JWT tokens
            refresh = RefreshToken.for_user(user)
            access_token = str(refresh.access_token)
            refresh_token = str(refresh)
            
            logger.info(f"User logged in: {user.username}")
            
            return Response({
                'success': True,
                'message': 'Login successful',
                'data': {
                    'user': UserProfileSerializer(user).data,
                    'tokens': {
                        'access': access_token,
                        'refresh': refresh_token,
                    }
                }
            }, status=status.HTTP_200_OK)
        
        logger.warning(f"Failed login attempt for username: {username}")
        return Response({
            'success': False,
            'error': {
                'message': 'Invalid username or password'
            }
        }, status=status.HTTP_401_UNAUTHORIZED)


class UserLogoutView(APIView):
    """
    User logout endpoint (Simplified - No Blacklisting)
    POST: Just acknowledges logout (client should delete tokens)
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Logout current user"""
        logger.info(f"User logged out: {request.user.username}")
        
        return Response({
            'success': True,
            'message': 'Logout successful. Please delete tokens on client side.'
        }, status=status.HTTP_200_OK)


class TokenRefreshView(APIView):
    """
    Token refresh endpoint
    POST: Get new access token using refresh token
    """
    permission_classes = [AllowAny]
    authentication_classes = []
    
    def post(self, request):
        """Refresh access token"""
        refresh_token = request.data.get('refresh')
        
        if not refresh_token:
            return Response({
                'success': False,
                'error': {
                    'message': 'Refresh token is required'
                }
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            refresh = RefreshToken(refresh_token)
            access_token = str(refresh.access_token)
            
            # Get user info
            user_id = refresh.get('user_id')
            user = User.objects.get(id=user_id)
            
            return Response({
                'success': True,
                'message': 'Token refreshed successfully',
                'data': {
                    'access': access_token,
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                    }
                }
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Token refresh error: {str(e)}")
            return Response({
                'success': False,
                'error': {
                    'message': 'Invalid or expired refresh token',
                    'details': str(e)
                }
            }, status=status.HTTP_401_UNAUTHORIZED)


class UserProfileView(APIView):
    """
    User profile endpoint
    GET: Get current user profile
    PATCH/PUT: Update current user profile
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get authenticated user's profile"""
        serializer = UserProfileSerializer(request.user)
        return Response({
            'success': True,
            'data': serializer.data
        }, status=status.HTTP_200_OK)
    
    def patch(self, request):
        """Partially update user profile"""
        serializer = UserUpdateSerializer(
            request.user,
            data=request.data,
            partial=True
        )
        
        if serializer.is_valid():
            serializer.save()
            logger.info(f"Profile updated: {request.user.username}")
            
            return Response({
                'success': True,
                'message': 'Profile updated successfully',
                'data': UserProfileSerializer(request.user).data
            }, status=status.HTTP_200_OK)
        
        return Response({
            'success': False,
            'error': {
                'message': 'Validation failed',
                'details': serializer.errors
            }
        }, status=status.HTTP_400_BAD_REQUEST)
    
    def put(self, request):
        """Full update user profile"""
        return self.patch(request)


class UserListView(APIView):
    """
    User list endpoint (admin only)
    GET: Get all users
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get all users (admin only)"""
        if not request.user.is_staff:
            return Response({
                'success': False,
                'error': {
                    'message': 'Admin access required'
                }
            }, status=status.HTTP_403_FORBIDDEN)
        
        users = User.objects.all()
        serializer = UserProfileSerializer(users, many=True)
        
        return Response({
            'success': True,
            'data': {
                'users': serializer.data,
                'count': users.count()
            }
        }, status=status.HTTP_200_OK)