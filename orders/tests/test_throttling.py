from __future__ import annotations

from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase


TEST_CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "throttle-cache",
    }
}


@override_settings(
    CACHES=TEST_CACHES,
    CACHALOT_ENABLED=False,
    REST_FRAMEWORK={
        "DEFAULT_AUTHENTICATION_CLASSES": [
            "rest_framework.authentication.TokenAuthentication",
        ],
        "DEFAULT_PERMISSION_CLASSES": [
            "rest_framework.permissions.AllowAny",
        ],
        "DEFAULT_THROTTLE_CLASSES": [
            "rest_framework.throttling.AnonRateThrottle",
            "rest_framework.throttling.UserRateThrottle",
        ],
        "DEFAULT_THROTTLE_RATES": {
            "anon": "1/min",
            "user": "1/min",
        },
    },
)
class ThrottlingTests(APITestCase):
    def setUp(self):
        super().setUp()
        cache.clear()

    def test_throttling_kicks_in(self):
        # Делаем анонимный запрос на login 2 раза.
        # Первый пройдёт (400/401), второй должен быть 429.
        r1 = self.client.post(
            "/api/user/login",
            {"email": "noone@test.com", "password": "bad"},
            format="json",
        )
        self.assertNotEqual(r1.status_code, 429)

        r2 = self.client.post(
            "/api/user/login",
            {"email": "noone@test.com", "password": "bad"},
            format="json",
        )
        self.assertEqual(r2.status_code, 429)
