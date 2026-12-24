from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Role(models.TextChoices):
    STUDENT = 'student', 'Student'
    TECHNICIAN = 'technician', 'Technician'
    ADMINISTRATOR = 'administrator', 'Administrator'


class UserManager(BaseUserManager):
    def get_by_natural_key(self, email):
        return self.get(email=email.strip().lower())

    def create_user(self, email, password=None, **fields):
        if not email:
            raise ValueError('An email address is required.')
        user = self.model(email=email, **fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **fields):
        """Used by "manage.py createsuperuser", the only way to add an administrator."""
        fields['role'] = Role.ADMINISTRATOR
        return self.create_user(email, password, **fields)


class User(AbstractBaseUser):
    """One table for all three roles. The password column stores a bcrypt hash."""

    user_id = models.BigAutoField(primary_key=True)
    full_name = models.CharField(max_length=120)
    student_id = models.CharField(max_length=30, unique=True, null=True, blank=True)
    email = models.EmailField(max_length=254, unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    phone = models.CharField(max_length=20, blank=True)
    room = models.ForeignKey(
        'facilities.Room', on_delete=models.PROTECT, null=True, blank=True, related_name='residents'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    class Meta:
        db_table = 'users'
        ordering = ['full_name', 'user_id']
        indexes = [models.Index(fields=['role', 'is_active'], name='idx_user_role_active')]
        constraints = [
            models.CheckConstraint(condition=Q(role__in=Role.values), name='ck_user_role_valid'),
            models.CheckConstraint(
                condition=(
                    Q(role=Role.STUDENT, student_id__isnull=False)
                    | (~Q(role=Role.STUDENT) & Q(student_id__isnull=True))
                ),
                name='ck_user_student_id_matches_role',
            ),
        ]

    def save(self, *args, **kwargs):
        # Stored in lower case so the unique constraint is case-insensitive.
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.full_name} ({self.role})'

    @property
    def is_student(self):
        return self.role == Role.STUDENT

    @property
    def is_technician(self):
        return self.role == Role.TECHNICIAN

    @property
    def is_administrator(self):
        return self.role == Role.ADMINISTRATOR
