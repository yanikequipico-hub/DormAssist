import re

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from facilities.models import Room
from facilities.serializers import RoomBriefSerializer

from .models import Role, User


class PersonSerializer(serializers.ModelSerializer):
    """Contact details shown next to requests and work orders."""

    class Meta:
        model = User
        fields = ['user_id', 'full_name', 'student_id', 'email', 'phone', 'is_active']
        read_only_fields = fields


class UserFieldValidation:
    """Rules shared by registration, profile editing and user management."""

    def validate_full_name(self, value):
        if len(value) < 2:
            raise serializers.ValidationError('Enter the full name.')
        return value

    def validate_email(self, value):
        value = value.lower()
        others = User.objects.filter(email=value)
        if self.instance:
            others = others.exclude(pk=self.instance.pk)
        if others.exists():
            raise serializers.ValidationError('An account with this email address already exists.')
        return value

    def validate_phone(self, value):
        if value and not re.fullmatch(r'[0-9+()\-\s]{6,20}', value):
            raise serializers.ValidationError('Enter a valid phone number (6 to 20 digits).')
        return value

    def check_password_strength(self, password, attrs):
        candidate = User(
            full_name=attrs.get('full_name', getattr(self.instance, 'full_name', '')),
            email=attrs.get('email', getattr(self.instance, 'email', '')),
            student_id=attrs.get('student_id', getattr(self.instance, 'student_id', None)),
        )
        try:
            validate_password(password, candidate)
        except DjangoValidationError as error:
            raise serializers.ValidationError({'password': error.messages})


class LoginSerializer(serializers.Serializer):
    email = serializers.CharField(max_length=254)
    password = serializers.CharField(trim_whitespace=False, max_length=128)


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class RegisterSerializer(UserFieldValidation, serializers.ModelSerializer):
    """Public registration. Any role sent by the client is ignored."""

    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)
    student_id = serializers.CharField(max_length=30)

    class Meta:
        model = User
        fields = ['user_id', 'full_name', 'student_id', 'email', 'phone', 'password', 'role', 'created_at']
        read_only_fields = ['user_id', 'role', 'created_at']
        extra_kwargs = {'email': {'validators': []}}  # Checked in validate_email().

    def validate_student_id(self, value):
        if User.objects.filter(student_id=value).exists():
            raise serializers.ValidationError('An account with this student ID already exists.')
        return value

    def validate(self, attrs):
        self.check_password_strength(attrs['password'], attrs)
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(role=Role.STUDENT, **validated_data)


class ProfileSerializer(UserFieldValidation, serializers.ModelSerializer):
    """The signed-in user's own profile. Email, role and student ID are fixed."""

    room = RoomBriefSerializer(read_only=True)
    room_id = serializers.PrimaryKeyRelatedField(
        source='room', queryset=Room.objects.all(), allow_null=True, required=False
    )

    class Meta:
        model = User
        fields = [
            'user_id', 'full_name', 'student_id', 'email', 'role', 'phone',
            'room', 'room_id', 'is_active', 'created_at',
        ]
        read_only_fields = ['user_id', 'student_id', 'email', 'role', 'is_active', 'created_at']

    def validate_room_id(self, value):
        if value and self.instance and not self.instance.is_student:
            raise serializers.ValidationError('Only students can be linked to a dormitory room.')
        return value


class ChangePasswordSerializer(UserFieldValidation, serializers.Serializer):
    current_password = serializers.CharField(trim_whitespace=False, max_length=128)
    new_password = serializers.CharField(trim_whitespace=False, max_length=128)

    def validate_current_password(self, value):
        if not self.instance.check_password(value):
            raise serializers.ValidationError('The current password is incorrect.')
        return value

    def validate_new_password(self, value):
        try:
            validate_password(value, self.instance)
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.messages)
        return value


class UserManagementSerializer(UserFieldValidation, serializers.ModelSerializer):
    """Administrator view of an account. Administrator accounts cannot be created here."""

    role = serializers.ChoiceField(
        choices=Role.choices,
        required=False,
    )
    student_id = serializers.CharField(max_length=30, allow_null=True, allow_blank=True, required=False)
    password = serializers.CharField(
        write_only=True, required=False, trim_whitespace=False, max_length=128
    )
    room = RoomBriefSerializer(read_only=True)
    room_id = serializers.PrimaryKeyRelatedField(
        source='room', queryset=Room.objects.all(), allow_null=True, required=False
    )

    class Meta:
        model = User
        fields = [
            'user_id', 'full_name', 'student_id', 'email', 'role', 'phone', 'room', 'room_id',
            'is_active', 'created_at', 'last_login', 'password',
        ]
        read_only_fields = ['user_id', 'created_at', 'last_login']
        extra_kwargs = {'email': {'validators': []}}  # Checked in validate_email().

    def validate_role(self, value):
        if self.instance and value != self.instance.role:
            raise serializers.ValidationError('The role of an existing account cannot be changed.')
        if not self.instance and value == Role.ADMINISTRATOR:
            raise serializers.ValidationError('Administrator accounts cannot be created through the application.')
        return value

    def validate_student_id(self, value):
        value = value or None
        others = User.objects.filter(student_id=value)
        if self.instance:
            others = others.exclude(pk=self.instance.pk)
        if value and others.exists():
            raise serializers.ValidationError('An account with this student ID already exists.')
        return value

    def validate(self, attrs):
        if not self.instance:
            missing = {
                field: ['This field is required.'] for field in ('role', 'password') if not attrs.get(field)
            }
            if missing:
                raise serializers.ValidationError(missing)
        role = self.instance.role if self.instance else attrs['role']
        student_id = attrs.get('student_id', getattr(self.instance, 'student_id', None))
        if role == Role.STUDENT and not student_id:
            raise serializers.ValidationError({'student_id': ['A student ID is required for student accounts.']})
        if role != Role.STUDENT:
            if student_id:
                raise serializers.ValidationError({'student_id': ['Only student accounts have a student ID.']})
            if attrs.get('room'):
                raise serializers.ValidationError({'room_id': ['Only students can be linked to a dormitory room.']})
        if 'password' in attrs:
            self.check_password_strength(attrs['password'], attrs)
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        if password:
            instance.set_password(password)
        return super().update(instance, validated_data)
