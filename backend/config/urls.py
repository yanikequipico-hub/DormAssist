from django.urls import include, path

urlpatterns = [
    path('api/', include('accounts.urls')),
    path('api/', include('facilities.urls')),
    path('api/', include('maintenance.urls')),
    path('api/', include('work_orders.urls')),
    path('api/', include('preventive.urls')),
    path('api/', include('feedback.urls')),
    path('api/', include('dashboard.urls')),
]
