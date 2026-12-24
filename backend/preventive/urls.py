from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter()
router.register('preventive', views.PreventiveViewSet, basename='preventive')

urlpatterns = router.urls
