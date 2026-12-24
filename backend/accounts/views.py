from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import update_last_login
from django.db import transaction
from django.db.models import ProtectedError
from rest_framework import status
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError
from rest_framework.generics import CreateAPIView, RetrieveUpdateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from config.exceptions import ConflictError

from .models import Role, User
from .permissions import IsAdministrator
from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    LogoutSerializer,
    ProfileSerializer,
    RegisterSerializer,
    UserManagementSerializer,
)
from .services import revoke_refresh_tokens


class InvalidCredentials(APIException):
    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = 'The email address or password is incorrect.'
    default_code = 'invalid_credentials'


class RegisterView(CreateAPIView):
    serializer_class = RegisterSerializer
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'register'


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        password = serializer.validated_data['password']
        email = serializer.validated_data['email'].lower()

        user = User.objects.select_related('room__building').filter(email=email).first()
        if user is None:
            make_password(password)  # Spend the same time as a real check to avoid revealing accounts.
            raise InvalidCredentials()
        if not user.check_password(password):
            raise InvalidCredentials()
        if not user.is_active:
            raise PermissionDenied(
                'This account has been suspended. Contact the dormitory office.', 'account_suspended'
            )

        refresh = RefreshToken.for_user(user)
        update_last_login(None, user)
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': ProfileSerializer(user).data,
        })


class LogoutView(APIView):
    """Revoke the refresh token so it can no longer be used to obtain access tokens."""

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data['refresh'])
        except TokenError:
            raise ValidationError({'refresh': ['The refresh token is invalid or already revoked.']})
        if str(token.get('user_id')) != str(request.user.pk):
            raise PermissionDenied('This token belongs to another account.')
        token.blacklist()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProfileView(RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    @transaction.atomic
    def post(self, request):
        serializer = ChangePasswordSerializer(request.user, data=request.data)
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save(update_fields=['password'])
        revoke_refresh_tokens(request.user)
        return Response({'detail': 'Password changed. Please sign in again.'})


class UserViewSet(ModelViewSet):
    """Administrators manage student and technician accounts."""

    serializer_class = UserManagementSerializer
    permission_classes = [IsAdministrator]
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']
    query_filters = {'role': ('role', Role), 'is_active': ('is_active', bool)}
    search_fields = ['full_name', 'email', 'student_id', 'phone']
    ordering_fields = ['full_name', 'email', 'role', 'created_at']
    queryset = User.objects.select_related('room__building')

    def check_editable(self, user):
        if user.is_administrator:
            raise PermissionDenied('Administrator accounts cannot be changed here. Use your profile page.')

    @transaction.atomic
    def perform_update(self, serializer):
        self.check_editable(serializer.instance)
        user = serializer.save()
        if not user.is_active or 'password' in serializer.validated_data:
            revoke_refresh_tokens(user)

    @transaction.atomic
    def perform_destroy(self, instance):
        self.check_editable(instance)
        try:
            instance.delete()
        except ProtectedError:
            raise ConflictError('This user has maintenance records. Suspend the account instead.', 'protected')
