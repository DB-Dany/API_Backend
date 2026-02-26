from __future__ import annotations

from django.test import override_settings
from rest_framework.test import APITestCase

from shop.models import Shop
from users.models import User


TEST_CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "test-cache",
    }
}


@override_settings(
    CACHES=TEST_CACHES,
    CACHALOT_ENABLED=False,
    CELERY_TASK_ALWAYS_EAGER=True,
    CELERY_TASK_EAGER_PROPAGATES=True,
)
class UsersViewsTests(APITestCase):
    def test_register_and_login_buyer(self):
        r = self.client.post(
            "/api/user/register",
            {
                "first_name": "Ivan",
                "last_name": "Ivanov",
                "email": "buyer@test.com",
                "password": "123456",
                "role": "buyer",
            },
            format="json",
        )
        self.assertIn(r.status_code, (201, 400))  # 400 если пользователь уже был создан

        r = self.client.post(
            "/api/user/login",
            {"email": "buyer@test.com", "password": "123456"},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        self.assertIn("token", r.data)

        token = r.data["token"]
        r = self.client.get("/api/user/me", HTTP_AUTHORIZATION=f"Token {token}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["email"], "buyer@test.com")

    def test_register_supplier_creates_shop(self):
        self.client.post(
            "/api/user/register",
            {
                "first_name": "Supplier",
                "last_name": "Test",
                "email": "supplier@test.com",
                "password": "123456",
                "role": "supplier",
            },
            format="json",
        )

        user = User.objects.get(email="supplier@test.com")
        self.assertEqual(user.role, "supplier")
        self.assertTrue(Shop.objects.filter(user=user).exists())

    def test_contacts_crud(self):
        # register + login
        self.client.post(
            "/api/user/register",
            {
                "first_name": "Ivan",
                "last_name": "Ivanov",
                "email": "buyer2@test.com",
                "password": "123456",
                "role": "buyer",
            },
            format="json",
        )
        r = self.client.post(
            "/api/user/login",
            {"email": "buyer2@test.com", "password": "123456"},
            format="json",
        )
        token = r.data["token"]

        # create contact
        r = self.client.post(
            "/api/user/contacts",
            {
                "last_name": "Ivanov",
                "first_name": "Ivan",
                "middle_name": "Ivanovich",
                "email": "buyer2@test.com",
                "phone": "+79990000000",
                "city": "Moscow",
                "street": "Lenina",
                "house": "1",
                "building": "",
                "structure": "",
                "apartment": "10",
            },
            format="json",
            HTTP_AUTHORIZATION=f"Token {token}",
        )
        self.assertEqual(r.status_code, 201)
        contact_id = r.data["id"]

        # list contacts
        r = self.client.get("/api/user/contacts", HTTP_AUTHORIZATION=f"Token {token}")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(any(c["id"] == contact_id for c in r.data))

        # delete contact
        r = self.client.delete(f"/api/user/contacts/{contact_id}", HTTP_AUTHORIZATION=f"Token {token}")
        self.assertIn(r.status_code, (204, 200))
