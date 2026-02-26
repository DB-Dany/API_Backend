from django.contrib import admin
from django.urls import path, include

from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

import config.admin

# Настройка заголовков админки
admin.site.site_header = "Администрирование сервиса закупок"
admin.site.site_title = "Панель администратора"
admin.site.index_title = "Управление данными"

urlpatterns = [
    # Админка Django
    path("admin/", admin.site.urls),

    # -------------------------
    # API приложения
    # -------------------------
    # Пользователи: регистрация, логин, контакты доставки
    path("api/user/", include("users.urls")),

    # Каталог/поставщики: список товаров, управление приёмом заказов, импорт прайса
    path("api/shop/", include("shop.urls")),

    # Заказы: корзина, подтверждение, история заказов и пр.
    path("api/orders/", include("orders.urls")),

    # -------------------------
    # Восстановление пароля
    # -------------------------
    path(
        "api/password_reset/",
        include("django_rest_passwordreset.urls", namespace="password_reset"),
    ),

    # -------------------------
    # OpenAPI schema + Swagger UI
    # -------------------------
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]