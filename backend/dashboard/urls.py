from django.urls import path

from . import views

urlpatterns = [
    path('dashboard/student/', views.StudentDashboardView.as_view(), name='dashboard-student'),
    path('dashboard/technician/', views.TechnicianDashboardView.as_view(), name='dashboard-technician'),
    path('dashboard/admin/', views.AdminDashboardView.as_view(), name='dashboard-admin'),
]
