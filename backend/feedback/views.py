from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from config.exceptions import ConflictError
from maintenance.models import MaintenanceRequest, RequestStatus

from .models import Feedback
from .serializers import FeedbackSerializer


class FeedbackListView(ListAPIView):
    """All feedback for administrators; students only see what they submitted."""

    serializer_class = FeedbackSerializer
    query_filters = {
        'rating': ('rating', int),
        'category': ('request__category_id', int),
        'building': ('request__room__building_id', int),
    }
    search_fields = ['comment', 'request__title', 'request__student__full_name']
    ordering_fields = ['created_at', 'rating']

    def get_queryset(self):
        user = self.request.user
        if user.is_technician:
            raise PermissionDenied('Technicians cannot view student feedback.')
        queryset = Feedback.objects.select_related(
            'request__student', 'request__category', 'request__room__building'
        ).prefetch_related('request__work_orders__technician')
        return queryset if user.is_administrator else queryset.filter(request__student=user)


class RequestFeedbackView(APIView):
    """Read or submit the feedback of one maintenance request."""

    def get_request(self, request, pk):
        if request.user.is_technician:
            raise PermissionDenied('Technicians cannot view student feedback.')
        return get_object_or_404(MaintenanceRequest.objects.visible_to(request.user), pk=pk)

    def get(self, request, pk):
        item = self.get_request(request, pk)
        if not hasattr(item, 'feedback'):
            raise NotFound('No feedback has been submitted for this request.')
        return Response(FeedbackSerializer(item.feedback).data)

    def post(self, request, pk):
        item = self.get_request(request, pk)
        if not request.user.is_student:
            raise PermissionDenied('Only the student who reported the problem can submit feedback.')
        if item.status != RequestStatus.CLOSED:
            raise ConflictError('Feedback can be submitted after the repair is confirmed.', 'not_closed')
        if hasattr(item, 'feedback'):
            raise ConflictError('Feedback has already been submitted for this request.', 'duplicate_feedback')
        serializer = FeedbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(request=item)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
