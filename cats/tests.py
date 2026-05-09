from django.contrib.auth import get_user_model
from django.test import Client
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Cat, Tag


User = get_user_model()


class CatAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="owner", password="pass")
        self.tag = Tag.objects.create(name="Добрый", slug="kind")
        self.client.force_authenticate(self.user)

    def test_create_cat_with_tags(self):
        response = self.client.post(
            "/api/cats/",
            {
                "name": "Барсик",
                "age_months": 24,
                "sex": Cat.SEX_MALE,
                "breed": "Дворовый",
                "tag_ids": [self.tag.id],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Cat.objects.get().tags.count(), 1)

    def test_user_menu_pages_are_available(self):
        self.client.login(username="owner", password="pass")

        response = self.client.get("/cats/my/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_regular_user_cannot_open_admin_workspace(self):
        self.client.login(username="owner", password="pass")

        response = self.client.get("/manage/")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_user_can_open_admin_workspace(self):
        staff = User.objects.create_user(username="staff", password="pass", is_staff=True)
        self.client.login(username=staff.username, password="pass")

        response = self.client.get("/manage/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_login_redirects_regular_user_to_dashboard(self):
        client = Client()

        response = client.post("/accounts/login/", {"username": "owner", "password": "pass"})

        self.assertRedirects(response, "/dashboard/", fetch_redirect_response=False)

    def test_login_redirects_staff_user_to_admin_workspace(self):
        User.objects.create_user(username="manager", password="pass", is_staff=True)
        client = Client()

        response = client.post("/accounts/login/", {"username": "manager", "password": "pass"})

        self.assertRedirects(response, "/manage/", fetch_redirect_response=False)

    def test_mine_action_returns_only_user_cats(self):
        other_user = User.objects.create_user(username="other", password="pass")
        Cat.objects.create(owner=self.user, name="Мой", age_months=12)
        Cat.objects.create(owner=other_user, name="Чужой", age_months=10)

        response = self.client.get("/api/cats/mine/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Мой")
