from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import ListView, TemplateView, UpdateView
from drf_spectacular.utils import extend_schema
from rest_framework import generics, mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from cats.models import Tag

from .filters import RecommendationHistoryFilter
from .forms import UserPreferenceForm
from .models import RecommendationFeedback, RecommendationLog, UserPreference
from .permissions import IsRecommendationOwner
from .serializers import RecommendationFeedbackSerializer, RecommendationLogSerializer, UserPreferenceSerializer
from .services import RecommendationService


class PreferenceMeView(generics.GenericAPIView):
    name = "Мои предпочтения"
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = UserPreferenceSerializer

    def get_view_name(self):
        return "Мои предпочтения"

    def get_object(self):
        preference, _ = UserPreference.objects.get_or_create(user=self.request.user)
        return preference

    def get(self, request):
        serializer = UserPreferenceSerializer(self.get_object())
        return Response(serializer.data)

    def put(self, request):
        serializer = UserPreferenceSerializer(self.get_object(), data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request):
        serializer = UserPreferenceSerializer(self.get_object(), data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class RecommendationViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    name = "Рекомендации"
    serializer_class = RecommendationLogSerializer
    permission_classes = (permissions.IsAuthenticated, IsRecommendationOwner)
    filterset_class = RecommendationHistoryFilter
    ordering_fields = ("created_at", "score")

    def get_view_name(self):
        action = getattr(self, "action", None)
        if action == "history":
            return "История рекомендаций"
        if action == "feedback":
            return "Фидбек по рекомендации"
        if action == "clear_history":
            return "Очистка истории рекомендаций"
        if action == "stats":
            return "Статистика рекомендаций"
        return "Рекомендации"

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return RecommendationLog.objects.none()
        return RecommendationLog.objects.filter(user=self.request.user).select_related("cat", "user").prefetch_related("cat__tags")

    def list(self, request, *args, **kwargs):
        if request.query_params.get("history") == "true":
            return super().list(request, *args, **kwargs)

        preference, _ = UserPreference.objects.get_or_create(user=request.user)
        if not preference.is_active:
            raise ValidationError({"preferences": "Профиль предпочтений неактивен."})

        service = RecommendationService(request.user, preference)
        logs = service.recommend(request.query_params)
        page = self.paginate_queryset(logs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(logs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=("post",), serializer_class=RecommendationFeedbackSerializer)
    def feedback(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=("get",), url_path="history")
    @extend_schema(operation_id="recommendations_history_list")
    def history(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = RecommendationLogSerializer(page, many=True, context=self.get_serializer_context())
            return self.get_paginated_response(serializer.data)
        serializer = RecommendationLogSerializer(queryset, many=True, context=self.get_serializer_context())
        return Response(serializer.data)

    @action(detail=False, methods=("delete",), url_path="history/clear")
    def clear_history(self, request):
        self.get_queryset().delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=("get",), url_path="stats")
    def stats(self, request):
        queryset = self.get_queryset()
        feedback = RecommendationFeedback.objects.filter(user=request.user)
        return Response(
            {
                "total": queryset.count(),
                "liked": feedback.filter(feedback_type=RecommendationFeedback.LIKE).count(),
                "disliked": feedback.filter(feedback_type=RecommendationFeedback.DISLIKE).count(),
                "hidden": feedback.filter(feedback_type=RecommendationFeedback.HIDE).count(),
                "top_cats": list(
                    queryset.values("cat__id", "cat__name")
                    .annotate(total=Count("id"))
                    .order_by("-total", "cat__name")[:5]
                ),
            }
        )


class RecommendationHistoryDetailView(generics.GenericAPIView):
    name = "Запись истории рекомендаций"
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = RecommendationLogSerializer

    def get_view_name(self):
        return "Запись истории рекомендаций"

    @extend_schema(operation_id="recommendations_history_detail")
    def get(self, request, pk):
        try:
            log = RecommendationLog.objects.select_related("cat", "user").prefetch_related("cat__tags").get(
                pk=pk,
                user=request.user,
            )
        except RecommendationLog.DoesNotExist:
            return Response({"detail": "Запись истории не найдена."}, status=status.HTTP_404_NOT_FOUND)
        serializer = RecommendationLogSerializer(log, context={"request": request})
        return Response(serializer.data)


class PreferencePage(LoginRequiredMixin, UpdateView):
    form_class = UserPreferenceForm
    template_name = "recommendations/preferences.html"
    success_url = reverse_lazy("preferences")

    def get_object(self, queryset=None):
        preference, _ = UserPreference.objects.get_or_create(user=self.request.user)
        return preference

    def form_valid(self, form):
        messages.success(self.request, "Предпочтения сохранены.")
        return super().form_valid(form)


class RecommendationsPage(LoginRequiredMixin, TemplateView):
    template_name = "recommendations/recommendations.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        preference, _ = UserPreference.objects.get_or_create(user=self.request.user)
        selected_tags = self.request.GET.getlist("tags")
        params = {
            "limit": self.request.GET.get("limit", "8"),
            "min_score": self.request.GET.get("min_score", "0"),
            "exclude_viewed": self.request.GET.get("exclude_viewed", "false"),
            "tags": ",".join(selected_tags),
        }
        context["preference"] = preference
        context["all_tags"] = Tag.objects.all()
        context["selected_tags"] = selected_tags
        context["current_limit"] = params["limit"]
        context["current_min_score"] = params["min_score"]
        context["exclude_viewed"] = params["exclude_viewed"] in ("1", "true", "on", "yes")
        context["liked_count"] = RecommendationFeedback.objects.filter(
            user=self.request.user,
            feedback_type=RecommendationFeedback.LIKE,
        ).count()
        context["hidden_count"] = RecommendationFeedback.objects.filter(
            user=self.request.user,
            feedback_type=RecommendationFeedback.HIDE,
        ).count()
        context["history_count"] = RecommendationLog.objects.filter(user=self.request.user).count()
        if preference.is_active:
            service = RecommendationService(self.request.user, preference)
            context["logs"] = service.recommend(params)
        else:
            context["logs"] = []
        return context


class RecommendationHistoryPage(LoginRequiredMixin, ListView):
    template_name = "recommendations/history.html"
    context_object_name = "logs"
    paginate_by = 12

    def get_queryset(self):
        return (
            RecommendationLog.objects.filter(user=self.request.user)
            .select_related("cat")
            .prefetch_related("cat__tags")
            .order_by("-created_at")
        )


class RecommendationFeedbackPage(LoginRequiredMixin, View):
    def post(self, request, pk, feedback_type):
        allowed = {choice[0] for choice in RecommendationFeedback.FEEDBACK_CHOICES}
        log = get_object_or_404(RecommendationLog, pk=pk, user=request.user)
        if feedback_type not in allowed:
            messages.error(request, "Неизвестная реакция.")
            return redirect("recommendations-page")
        RecommendationFeedback.objects.update_or_create(
            log=log,
            defaults={"user": request.user, "feedback_type": feedback_type},
        )
        messages.success(request, "Реакция сохранена.")
        return redirect(request.POST.get("next") or "recommendations-page")
