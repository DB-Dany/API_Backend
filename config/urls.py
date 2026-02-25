from django.contrib import admin
from django.urls import path, include

import config.admin

# Настройка заголовков админки
admin.site.site_header = "Администрирование сервиса закупок"
admin.site.site_title = "Панель администратора"
admin.site.index_title = "Управление данными"

urlpatterns = [
    path("admin/", admin.site.urls),

    # Пользователи: регистрация, логин, контакты доставки
    path("api/user/", include("users.urls")),

    # Каталог/поставщики: список товаров, управление приёмом заказов, импорт прайса
    path("api/shop/", include("shop.urls")),

    # Заказы: корзина, подтверждение, история заказов и пр.
    path("api/orders/", include("orders.urls")),

    # Восстановление пароля
    path(
        "api/password_reset/",
        include("django_rest_passwordreset.urls", namespace="password_reset"),
    ),
]