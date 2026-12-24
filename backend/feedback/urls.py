from django.urls import path

from . import views

urlpatterns = [
    path('feedback/', views.FeedbackListView.as_view(), name='feedback-list'),
    path('requests/<int:pk>/feedback/', views.RequestFeedbackView.as_view(), name='request-feedback'),
]
