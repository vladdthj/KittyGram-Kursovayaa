from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .filters import CatFilter
from .forms import CatForm
from .models import Cat, Tag
from .permissions import IsOwnerOrReadOnly
from .serializers import CatSerializer, TagSerializer


class TagViewSet(viewsets.ReadOnlyModelViewSet):
    name = "Теги"
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = (permissions.AllowAny,)
    search_fields = ("name", "slug")
    ordering_fields = ("name",)

    def get_view_name(self):
        return "Теги"


class CatViewSet(viewsets.ModelViewSet):
    name = "Коты"
    queryset = Cat.objects.select_related("owner").prefetch_related("tags")
    serializer_class = CatSerializer
    permission_classes = (permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly)
    filterset_class = CatFilter
    search_fields = ("name", "breed", "description")
    ordering_fields = ("name", "age_months", "created_at")

    def get_view_name(self):
        return "Коты"

    @action(detail=False, methods=("get",), permission_classes=(permissions.IsAuthenticated,))
    def mine(self, request):
        queryset = self.filter_queryset(self.get_queryset().filter(owner=request.user))
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=("get",), permission_classes=(permissions.AllowAny,), url_path="popular")
    def popular(self, request):
        queryset = (
            self.get_queryset()
            .annotate(recommendation_count=Count("recommendation_logs"))
            .order_by("-recommendation_count", "-created_at")
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class CatExploreView(ListView):
    template_name = "cats/list.html"
    context_object_name = "cats"
    paginate_by = 12

    def get_queryset(self):
        queryset = Cat.objects.select_related("owner").prefetch_related("tags").order_by("-created_at")
        query = self.request.GET.get("q", "").strip()
        tag = self.request.GET.get("tag", "").strip()
        sex = self.request.GET.get("sex", "").strip()
        if query:
            queryset = queryset.filter(name__icontains=query) | queryset.filter(breed__icontains=query)
        if tag:
            queryset = queryset.filter(tags__slug=tag)
        if sex:
            queryset = queryset.filter(sex=sex)
        return queryset.distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["tags"] = Tag.objects.all()
        context["sex_choices"] = Cat.SEX_CHOICES
        context["selected_tag"] = self.request.GET.get("tag", "")
        context["selected_sex"] = self.request.GET.get("sex", "")
        context["query"] = self.request.GET.get("q", "")
        return context


class MyCatsView(LoginRequiredMixin, CatExploreView):
    template_name = "cats/my_cats.html"

    def get_queryset(self):
        return super().get_queryset().filter(owner=self.request.user)


class CatCreatePage(LoginRequiredMixin, CreateView):
    model = Cat
    form_class = CatForm
    template_name = "cats/form.html"
    success_url = reverse_lazy("my-cats")

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class CatUpdatePage(LoginRequiredMixin, UpdateView):
    model = Cat
    form_class = CatForm
    template_name = "cats/form.html"
    success_url = reverse_lazy("my-cats")

    def get_queryset(self):
        return Cat.objects.filter(owner=self.request.user)


class CatDeletePage(LoginRequiredMixin, DeleteView):
    model = Cat
    template_name = "cats/confirm_delete.html"
    success_url = reverse_lazy("my-cats")

    def get_queryset(self):
        return Cat.objects.filter(owner=self.request.user)
