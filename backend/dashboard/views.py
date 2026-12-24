"""Dashboard statistics. Every number is calculated from the database on each request."""
from datetime import timedelta

from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F, Q
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role, User
from accounts.permissions import IsAdministrator, IsStudent, IsTechnician
from facilities.models import Building
from feedback.models import Feedback
from maintenance.models import FINISHED_STATUSES, Category, MaintenanceRequest, Priority, RequestStatus, StatusHistory
from preventive.models import PreventiveMaintenance
from preventive.serializers import PreventiveSerializer
from work_orders.models import ACTIVE_STATUSES, WorkOrder, WorkOrderStatus
from work_orders.serializers import WorkOrderSerializer

RECENT_LIMIT = 8


def recent_activity(queryset):
    rows = queryset.select_related('request', 'changed_by').order_by('-changed_at', '-history_id')[:RECENT_LIMIT]
    return [
        {
            'history_id': row.history_id,
            'request_id': row.request_id,
            'title': row.request.title,
            'old_status': row.old_status,
            'new_status': row.new_status,
            'remarks': row.remarks,
            'changed_by': row.changed_by.full_name,
            'changed_at': row.changed_at,
        }
        for row in rows
    ]


def inspections(queryset, limit=5):
    rows = queryset.select_related('equipment__room__building', 'technician', 'created_by')
    return PreventiveSerializer(rows.order_by('scheduled_date', 'schedule_id')[:limit], many=True).data


class StudentDashboardView(APIView):
    permission_classes = [IsStudent]

    def get(self, request):
        own = MaintenanceRequest.objects.filter(student=request.user)
        S = RequestStatus
        # The five groups plus cancelled always add up to the total.
        counts = own.aggregate(
            total=Count('pk'),
            pending=Count('pk', filter=Q(status__in=[S.PENDING, S.REOPENED])),
            in_progress=Count('pk', filter=Q(status__in=[S.ASSIGNED, S.IN_PROGRESS])),
            awaiting_verification=Count('pk', filter=Q(status=S.AWAITING_VERIFICATION)),
            resolved=Count('pk', filter=Q(status=S.CLOSED)),
            cancelled=Count('pk', filter=Q(status=S.CANCELLED)),
        )
        awaiting = own.filter(status=S.AWAITING_VERIFICATION).order_by('updated_at')
        return Response({
            'counts': counts,
            'awaiting_verification': list(awaiting.values('request_id', 'title', 'updated_at')),
            'recent_activity': recent_activity(StatusHistory.objects.filter(request__student=request.user)),
        })


class TechnicianDashboardView(APIView):
    permission_classes = [IsTechnician]

    def get(self, request):
        orders = WorkOrder.objects.visible_to(request.user)
        activities = PreventiveMaintenance.objects.visible_to(request.user)
        counts = orders.aggregate(
            assigned=Count('pk', filter=Q(status__in=ACTIVE_STATUSES)),
            active_repairs=Count('pk', filter=Q(status=WorkOrderStatus.IN_PROGRESS)),
            completed=Count('pk', filter=Q(status=WorkOrderStatus.COMPLETED)),
            urgent=Count('pk', filter=Q(status__in=ACTIVE_STATUSES, request__priority=Priority.URGENT)),
        )
        counts['upcoming_inspections'] = activities.upcoming().count()
        counts['overdue_inspections'] = activities.overdue().count()
        recent = orders.select_related(
            'technician', 'assigned_by', 'request__student', 'request__room__building',
            'request__equipment', 'request__category',
        ).prefetch_related('attachments__uploaded_by')[:RECENT_LIMIT]
        return Response({
            'counts': counts,
            'recent_work_orders': WorkOrderSerializer(recent, many=True).data,
            'inspections': inspections(activities.filter(status='scheduled')),
        })


class AdminDashboardView(APIView):
    """System-wide statistics. ?days=N limits request figures to requests created in that period."""

    permission_classes = [IsAdministrator]

    def get_period_start(self):
        raw = self.request.query_params.get('days', '')
        if not raw:
            return None
        if not (raw.isascii() and raw.isdigit() and 1 <= int(raw[:6]) <= 3650):
            raise ValidationError({'days': ['Enter a number of days between 1 and 3650.']})
        return timezone.now() - timedelta(days=int(raw))

    def get(self, request):
        start = self.get_period_start()
        requests = MaintenanceRequest.objects.all()
        feedback = Feedback.objects.all()
        if start:
            requests = requests.filter(created_at__gte=start)
            feedback = feedback.filter(request__created_at__gte=start)

        is_open = ~Q(status__in=FINISHED_STATUSES)
        counts = requests.aggregate(
            total=Count('pk'),
            open=Count('pk', filter=is_open),
            closed=Count('pk', filter=Q(status=RequestStatus.CLOSED)),
            urgent=Count('pk', filter=is_open & Q(priority=Priority.URGENT)),
            unassigned=Count('pk', filter=Q(status__in=[RequestStatus.PENDING, RequestStatus.REOPENED])),
        )
        resolution = requests.filter(status=RequestStatus.CLOSED).aggregate(
            average=Avg(ExpressionWrapper(F('closed_at') - F('created_at'), output_field=DurationField()))
        )['average']

        by_status = dict(requests.order_by().values_list('status').annotate(Count('pk')))
        by_priority = dict(requests.order_by().values_list('priority').annotate(Count('pk')))
        ratings = dict(feedback.order_by().values_list('rating').annotate(Count('pk')))
        average_rating = feedback.aggregate(average=Avg('rating'))['average']
        scheduled = PreventiveMaintenance.objects.all()

        return Response({
            'counts': counts,
            'average_resolution_hours': round(resolution.total_seconds() / 3600, 1) if resolution else None,
            'by_status': [
                {'key': key, 'label': label, 'count': by_status.get(key, 0)}
                for key, label in RequestStatus.choices
            ],
            'by_priority': [
                {'key': key, 'label': label, 'count': by_priority.get(key, 0)}
                for key, label in Priority.choices
            ],
            'by_category': self.group_counts(requests, Category, 'category_id', 'category_name'),
            'by_building': self.group_counts(requests, Building, 'room__building_id', 'building_name'),
            'by_month': self.monthly_counts(),
            'technician_workload': list(
                User.objects.filter(role=Role.TECHNICIAN).annotate(
                    assigned=Count('work_orders', filter=Q(work_orders__status=WorkOrderStatus.ASSIGNED)),
                    in_progress=Count('work_orders', filter=Q(work_orders__status=WorkOrderStatus.IN_PROGRESS)),
                    completed=Count('work_orders', filter=Q(work_orders__status=WorkOrderStatus.COMPLETED)),
                ).order_by('full_name').values(
                    'user_id', 'full_name', 'is_active', 'assigned', 'in_progress', 'completed'
                )
            ),
            'inspections': {
                'upcoming_count': scheduled.upcoming().count(),
                'overdue_count': scheduled.overdue().count(),
                'upcoming': inspections(scheduled.upcoming()),
                'overdue': inspections(scheduled.overdue()),
            },
            'satisfaction': {
                'average': round(average_rating, 2) if average_rating else None,
                'total': sum(ratings.values()),
                'distribution': [{'rating': value, 'count': ratings.get(value, 0)} for value in range(5, 0, -1)],
            },
            'recent_activity': recent_activity(StatusHistory.objects.all()),
        })

    def group_counts(self, requests, model, group_field, name_field):
        """Count requests per category or building, including those with zero."""
        totals = dict(requests.order_by().values_list(group_field).annotate(Count('pk')))
        rows = [
            {'id': pk, 'label': name, 'count': totals.get(pk, 0)}
            for pk, name in model.objects.values_list('pk', name_field)
        ]
        return sorted(rows, key=lambda row: (-row['count'], row['label']))

    def monthly_counts(self):
        """Requests submitted in each of the last six months, oldest first. Not limited by ?days."""
        month = timezone.localdate().replace(day=1)
        months = [month]
        while len(months) < 6:
            month = (month - timedelta(days=1)).replace(day=1)
            months.insert(0, month)
        totals = {
            row['month'].date(): row['count']
            for row in MaintenanceRequest.objects.order_by().annotate(month=TruncMonth('created_at'))
            .values('month').annotate(count=Count('pk'))
        }
        return [{'month': m.strftime('%Y-%m'), 'count': totals.get(m, 0)} for m in months]
