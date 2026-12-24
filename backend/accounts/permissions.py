"""Role checks. Object-level rules live in each queryset's visible_to() method."""
from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsStudent(BasePermission):
    message = 'Only students can perform this action.'

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_student


class IsTechnician(BasePermission):
    message = 'Only technicians can perform this action.'

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_technician


class IsAdministrator(BasePermission):
    message = 'Only administrators can perform this action.'

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_administrator


class IsAdministratorOrReadOnly(BasePermission):
    message = 'Only administrators can change this information.'

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return request.method in SAFE_METHODS or request.user.is_administrator
