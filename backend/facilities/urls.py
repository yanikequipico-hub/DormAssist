from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter()
router.register('buildings', views.BuildingViewSet, basename='building')
router.register('rooms', views.RoomViewSet, basename='room')
router.register('equipment', views.EquipmentViewSet, basename='equipment')

urlpatterns = router.urls
