"""Small query-string filter used by every list endpoint.

A view declares which parameters it accepts:
    query_filters = {'status': ('status', RequestStatus), 'room': ('room_id', int)}
The second value describes the type: int, bool, date, or a TextChoices class.
Choice filters accept several comma-separated values (?status=pending,reopened).
"""
from datetime import date

from rest_framework.exceptions import ValidationError
from rest_framework.filters import BaseFilterBackend


def parse_value(param, raw, kind):
    if kind is bool:
        if raw.lower() in ('true', '1'):
            return True
        if raw.lower() in ('false', '0'):
            return False
        raise ValidationError({param: ['Use true or false.']})
    if kind is int:
        # Limit the length so the number always fits a SQLite integer.
        if raw.isascii() and raw.isdigit() and len(raw) <= 18:
            return int(raw)
        raise ValidationError({param: ['Enter a valid whole number.']})
    if kind is date:
        try:
            return date.fromisoformat(raw)
        except ValueError:
            raise ValidationError({param: ['Use the date format YYYY-MM-DD.']})
    values = raw.split(',')
    invalid = [value for value in values if value not in kind.values]
    if invalid:
        raise ValidationError({param: [f'"{invalid[0]}" is not a valid choice.']})
    return values


class QueryParamFilterBackend(BaseFilterBackend):
    def filter_queryset(self, request, queryset, view):
        for param, (lookup, kind) in getattr(view, 'query_filters', {}).items():
            raw = request.query_params.get(param, '').strip()
            if raw:
                value = parse_value(param, raw, kind)
                key = f'{lookup}__in' if isinstance(value, list) else lookup
                queryset = queryset.filter(**{key: value})
        return queryset
