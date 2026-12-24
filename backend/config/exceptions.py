"""Consistent API errors.

Every error response has the same shape:
    {"detail": "Readable message", "code": "machine_code", "errors": {"field": ["message"]}}
"errors" is only filled in for validation failures.
"""
from django.db import IntegrityError
from django.db.models import ProtectedError
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import APIException, NotFound, ValidationError
from rest_framework.views import exception_handler


class ConflictError(APIException):
    """The request is valid but clashes with the current state of the data."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = 'This action conflicts with the current state of the record.'
    default_code = 'conflict'


def first_message(value):
    """Return the first readable message inside a nested DRF error structure."""
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, (list, tuple)):
        return first_message(value[0]) if value else 'Invalid input.'
    return str(value)


def api_exception_handler(exc, context):
    if isinstance(exc, Http404):
        exc = NotFound('This record does not exist or you do not have access to it.')
    elif isinstance(exc, ProtectedError):
        exc = ConflictError('This record is linked to other records and cannot be deleted.', 'protected')
    elif isinstance(exc, IntegrityError):
        exc = ConflictError('This change conflicts with an existing record.', 'integrity_error')

    response = exception_handler(exc, context)
    if response is None:
        return None

    data = response.data
    if isinstance(exc, ValidationError):
        errors = data if isinstance(data, dict) else {'non_field_errors': data}
        response.data = {'detail': first_message(errors), 'code': 'validation_error', 'errors': errors}
    else:
        detail = data.get('detail', 'Request failed.')
        code = data.get('code') or getattr(detail, 'code', None) or 'error'
        response.data = {'detail': str(detail), 'code': str(code), 'errors': {}}
    return response
