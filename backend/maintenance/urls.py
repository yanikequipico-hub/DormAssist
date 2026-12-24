from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter()
router.register('categories', views.CategoryViewSet, basename='category')
router.register('requests', views.RequestViewSet, basename='request')
router.register('attachments', views.AttachmentViewSet, basename='attachment')

urlpatterns = router.urls
