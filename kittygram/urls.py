from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth.views import LogoutView
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from cats.views import CatCreatePage, CatDeletePage, CatExploreView, CatUpdatePage, CatViewSet, MyCatsView, TagViewSet
from kittygram.views import AdminWorkspaceView, DashboardView, HomeView, RoleAwareLoginView, RoleRedirectView, SignupView
from recommendations.views import (
    PreferenceMeView,
    PreferencePage,
    RecommendationFeedbackPage,
    RecommendationHistoryDetailView,
    RecommendationHistoryPage,
    RecommendationViewSet,
    RecommendationsPage,
)


router = DefaultRouter()
router.register("cats", CatViewSet, basename="cats")
router.register("tags", TagViewSet, basename="tags")
router.register("recommendations", RecommendationViewSet, basename="recommendations")

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("go/", RoleRedirectView.as_view(), name="role-redirect"),
    path("manage/", AdminWorkspaceView.as_view(), name="admin-workspace"),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("cats/", CatExploreView.as_view(), name="cat-list"),
    path("cats/my/", MyCatsView.as_view(), name="my-cats"),
    path("cats/new/", CatCreatePage.as_view(), name="cat-create"),
    path("cats/<int:pk>/edit/", CatUpdatePage.as_view(), name="cat-edit"),
    path("cats/<int:pk>/delete/", CatDeletePage.as_view(), name="cat-delete"),
    path("preferences/", PreferencePage.as_view(), name="preferences"),
    path("recommendations/", RecommendationsPage.as_view(), name="recommendations-page"),
    path("recommendations/history/", RecommendationHistoryPage.as_view(), name="recommendations-history-page"),
    path(
        "recommendations/<int:pk>/feedback/<str:feedback_type>/",
        RecommendationFeedbackPage.as_view(),
        name="recommendation-feedback-page",
    ),
    path("accounts/login/", RoleAwareLoginView.as_view(), name="login"),
    path("accounts/logout/", LogoutView.as_view(), name="logout"),
    path("accounts/signup/", SignupView.as_view(), name="signup"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    path("api/preferences/me/", PreferenceMeView.as_view(), name="preferences-me"),
    path("api/recommendations/history/<int:pk>/", RecommendationHistoryDetailView.as_view(), name="recommendation-history-detail"),
    path("api/", include(router.urls)),
    path("api/auth/", include("rest_framework.urls")),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
