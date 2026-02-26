from __future__ import annotations

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core import mail
from django.test import override_settings
from rest_framework.test import APITransactionTestCase

from orders.models import Order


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
    quantity: 2
    parameters:
      Color: black
"""


@override_settings(
    CACHES=TEST_CACHES,
    CACHALOT_ENABLED=False,
    CELERY_TASK_ALWAYS_EAGER=True,
    CELERY_TASK_EAGER_PROPAGATES=True,
    THROTTLE_ANON="1000/min",
    THROTTLE_USER="1000/min",
)
class OrdersViewsTests(APITransactionTestCase):
    def _register_and_login(self, email: str, role: str) -> str:
        self.client.post(
            "/api/user/register",
            {
                "first_name": "T",
                "last_name": "T",
                "email": email,
                "password": "123456",
                "role": role,
            },
            format="json",
        )
        r = self.client.post(
            "/api/user/login",
            {"email": email, "password": "123456"},
            format="json",
        )
        return r.data["token"]

    def _import_price(self, supplier_token: str):
        f = SimpleUploadedFile("price.yaml", YAML_BYTES, content_type="application/x-yaml")
        r = self.client.post(
            "/api/shop/update/",
            {"file": f},
            format="multipart",
            HTTP_AUTHORIZATION=f"Token {supplier_token}",
        )
        self.assertEqual(r.status_code, 200)

    def _create_contact(self, buyer_token: str) -> int:
        r = self.client.post(
            "/api/user/contacts",
            {
                "last_name": "Ivanov",
                "first_name": "Ivan",
                "middle_name": "Ivanovich",
                "email": "buyer@test.com",
                "phone": "+79990000000",
                "city": "Moscow",
                "street": "Lenina",
                "house": "1",
                "building": "",
                "structure": "",
                "apartment": "10",
            },
            format="json",
            HTTP_AUTHORIZATION=f"Token {buyer_token}",
        )
        self.assertEqual(r.status_code, 201)
        return r.data["id"]

    def test_basket_add_and_confirm_sends_emails(self):
        supplier_token = self._register_and_login("supplier_orders@test.com", "supplier")
        buyer_token = self._register_and_login("buyer_orders@test.com", "buyer")
        self._import_price(supplier_token)

        # take first product_info id
        r = self.client.get("/api/shop/products/")
        self.assertEqual(r.status_code, 200)
        product_info_id = r.data[0]["id"]

        # try to add too much -> 400 and basket remains empty
        r = self.client.post(
            "/api/orders/basket/",
            {"product_info": product_info_id, "quantity": 999},
            format="json",
            HTTP_AUTHORIZATION=f"Token {buyer_token}",
        )
        self.assertEqual(r.status_code, 400)

        r = self.client.get("/api/orders/basket/", HTTP_AUTHORIZATION=f"Token {buyer_token}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data.get("items", [])), 0)

        # add 1 item successfully
        r = self.client.post(
            "/api/orders/basket/",
            {"product_info": product_info_id, "quantity": 1},
            format="json",
            HTTP_AUTHORIZATION=f"Token {buyer_token}",
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data.get("items", [])), 1)

        contact_id = self._create_contact(buyer_token)

        # confirm order -> should send 2 emails (eager celery)
        mail.outbox = []
        r = self.client.post(
            "/api/orders/confirm/",
            {"contact_id": contact_id},
            format="json",
            HTTP_AUTHORIZATION=f"Token {buyer_token}",
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["status"], Order.STATUS_CONFIRMED)
        self.assertEqual(len(mail.outbox), 2)

        # Orders list should contain 1 confirmed order
        r = self.client.get("/api/orders/", HTTP_AUTHORIZATION=f"Token {buyer_token}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data), 1)
