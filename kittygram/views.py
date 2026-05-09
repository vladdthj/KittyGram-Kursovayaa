from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, RedirectView, TemplateView

from cats.models import Cat, Tag
from recommendations.models import RecommendationFeedback, RecommendationLog, UserPreference


User = get_user_model()


class HomeView(TemplateView):
    template_name = "pages/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["cats_count"] = Cat.objects.count()
        context["recommendations_count"] = RecommendationLog.objects.count()
        context["likes_count"] = RecommendationFeedback.objects.filter(
            feedback_type=RecommendationFeedback.LIKE,
        ).count()
        context["featured_cats"] = Cat.objects.select_related("owner").prefetch_related("tags")[:3]
        return context


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "pages/dashboard.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_staff:
            return redirect("admin-workspace")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        preference, _ = UserPreference.objects.get_or_create(user=self.request.user)
        logs = RecommendationLog.objects.filter(user=self.request.user).select_related("cat").prefetch_related("cat__tags")
        context["preference"] = preference
        context["recent_logs"] = logs[:5]
        context["my_cats_count"] = Cat.objects.filter(owner=self.request.user).count()
        context["recommendations_count"] = logs.count()
        context["liked_count"] = RecommendationFeedback.objects.filter(
            user=self.request.user,
            feedback_type=RecommendationFeedback.LIKE,
        ).count()
        return context


class AdminWorkspaceView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    template_name = "pages/admin_workspace.html"

    def test_func(self):
        return self.request.user.is_staff

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        feedback = RecommendationFeedback.objects.all()
        context["stats"] = {
            "users": User.objects.count(),
            "cats": Cat.objects.count(),
            "tags": Tag.objects.count(),
            "preferences": UserPreference.objects.count(),
            "recommendations": RecommendationLog.objects.count(),
            "likes": feedback.filter(feedback_type=RecommendationFeedback.LIKE).count(),
            "hidden": feedback.filter(feedback_type=RecommendationFeedback.HIDE).count(),
        }
        context["recent_users"] = User.objects.order_by("-date_joined")[:5]
        context["recent_cats"] = Cat.objects.select_related("owner").prefetch_related("tags").order_by("-created_at")[:6]
        context["recent_logs"] = (
            RecommendationLog.objects.select_related("user", "cat")
            .prefetch_related("cat__tags")
            .order_by("-created_at")[:6]
        )
        context["recent_feedback"] = (
            RecommendationFeedback.objects.select_related("user", "log__cat")
            .order_by("-created_at")[:6]
        )
        return context


class RoleAwareLoginView(LoginView):
    template_name = "registration/login.html"

    def get_success_url(self):
        if self.request.user.is_staff:
            return reverse_lazy("admin-workspace")
        return reverse_lazy("dashboard")


class RoleRedirectView(LoginRequiredMixin, RedirectView):
    permanent = False

    def get_redirect_url(self, *args, **kwargs):
        if self.request.user.is_staff:
            return reverse_lazy("admin-workspace")
        return reverse_lazy("dashboard")


class SignupView(CreateView):
    form_class = UserCreationForm
    template_name = "registration/signup.html"
    success_url = reverse_lazy("login")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("role-redirect")
        return super().dispatch(request, *args, **kwargs)
