from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from cats.models import Cat, Tag
from .models import RecommendationFeedback, RecommendationLog, UserPreference


User = get_user_model()


class RecommendationAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="alice", password="pass")
        self.other_user = User.objects.create_user(username="bob", password="pass")
        self.calm = Tag.objects.create(name="Спокойный", slug="calm")
        self.playful = Tag.objects.create(name="Игривый", slug="playful")
        self.cat = Cat.objects.create(
            owner=self.other_user,
            name="Муся",
            age_months=18,
            sex=Cat.SEX_FEMALE,
            breed="Сибирская",
        )
        self.cat.tags.add(self.calm)
        self.client.force_authenticate(self.user)

    def test_user_can_update_preferences(self):
        response = self.client.patch(
            reverse("preferences-me"),
            {
                "preferred_tag_ids": [self.calm.id],
                "min_age_months": 6,
                "max_age_months": 48,
                "sex": Cat.SEX_FEMALE,
                "breed": "Сибирская",
                "is_active": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        preference = UserPreference.objects.get(user=self.user)
        self.assertEqual(preference.preferred_tags.count(), 1)

    def test_age_validation_rejects_invalid_range(self):
        response = self.client.patch(
            reverse("preferences-me"),
            {"min_age_months": 72, "max_age_months": 12},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("max_age_months", response.data)

    def test_recommendations_return_matching_cat(self):
        preference = UserPreference.objects.create(
            user=self.user,
            min_age_months=6,
            max_age_months=48,
            sex=Cat.SEX_FEMALE,
            breed="Сибирская",
        )
        preference.preferred_tags.add(self.calm)

        response = self.client.get("/api/recommendations/?limit=5&min_score=0.5")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["cat"]["name"], "Муся")
        self.assertTrue(RecommendationLog.objects.filter(user=self.user, cat=self.cat).exists())

    def test_feedback_for_foreign_log_is_forbidden_by_validation(self):
        foreign_log = RecommendationLog.objects.create(
            user=self.other_user,
            cat=self.cat,
            score="0.700",
            reasons=["test"],
            request_hash="foreign",
        )

        response = self.client.post(
            "/api/recommendations/feedback/",
            {"log": foreign_log.id, "feedback_type": RecommendationFeedback.LIKE},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("log", response.data)

    def test_hidden_cat_is_excluded_from_next_recommendation(self):
        preference = UserPreference.objects.create(user=self.user)
        preference.preferred_tags.add(self.calm)
        log = RecommendationLog.objects.create(
            user=self.user,
            cat=self.cat,
            score="0.700",
            reasons=["test"],
            request_hash="first",
        )
        RecommendationFeedback.objects.create(user=self.user, log=log, feedback_type=RecommendationFeedback.HIDE)

        response = self.client.get("/api/recommendations/?limit=5")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)

    def test_recommendation_stats_returns_feedback_counts(self):
        log = RecommendationLog.objects.create(
            user=self.user,
            cat=self.cat,
            score="0.700",
            reasons=["test"],
            request_hash="stats",
        )
        RecommendationFeedback.objects.create(user=self.user, log=log, feedback_type=RecommendationFeedback.LIKE)

        response = self.client.get("/api/recommendations/stats/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["liked"], 1)

    def test_recommendation_page_is_available_for_user(self):
        self.client.login(username="alice", password="pass")

        response = self.client.get("/recommendations/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_recommendation_page_supports_user_filters(self):
        UserPreference.objects.create(user=self.user, is_active=True)
        self.client.login(username="alice", password="pass")

        response = self.client.get(
            "/recommendations/",
            {"limit": "4", "min_score": "0.3", "tags": [self.calm.slug], "exclude_viewed": "true"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "Быстрый фильтр")
