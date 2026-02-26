from __future__ import annotations

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase


TEST_CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "test-cache",
    }
}


YAML_BYTES = b"""
shop: TestShop
categories:
  - id: 1
    name: Phones
goods:
  - id: 10
    category: 1
    model: apple/iphone
    name: iPhone 13
    price: 1000
    price_rrc: 1100
    quantity: 5
    parameters:
      Color: black
"""


@override_settings(
    CACHES=TEST_CACHES,
    CACHALOT_ENABLED=False,
    CELERY_TASK_ALWAYS_EAGER=True,
    CELERY_TASK_EAGER_PROPAGATES=True,
)
class ShopViewsTests(APITestCase):
    def _register_and_login_supplier(self) -> str:
        self.client.post(
            "/api/user/register",
            {
                "first_name": "S",
                "last_name": "S",
                "email": "supplier3@test.com",
                "password": "123456",
                "role": "supplier",
            },
            format="json",
        )
        r = self.client.post(
            "/api/user/login",
            {"email": "supplier3@test.com", "password": "123456"},
            format="json",
        )
        return r.data["token"]

    def test_supplier_update_and_catalog(self):
        token = self._register_and_login_supplier()

        f = SimpleUploadedFile("price.yaml", YAML_BYTES, content_type="application/x-yaml")
        r = self.client.post(
            "/api/shop/update/",
            {"file": f},
            format="multipart",
            HTTP_AUTHORIZATION=f"Token {token}",
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["status"], "ok")

        # Public catalog should show 1 item
        r = self.client.get("/api/shop/products/")
        self.assertEqual(r.status_code, 200)
        self.assertGreaterEqual(len(r.data), 1)

        # supplier can disable state
        r = self.client.post(
            "/api/shop/state/",
            {"is_active": False},
            format="json",
            HTTP_AUTHORIZATION=f"Token {token}",
        )
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.data["is_active"])

        # catalog should become empty because shop is inactive
        r = self.client.get("/api/shop/products/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data), 0)
