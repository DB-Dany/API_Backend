from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import Contact

User = get_user_model()


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """
    Кастомный UserAdmin нужен, чтобы:
    - поле role красиво отображалось в админке
    - заголовки секций (fieldsets) были по-русски
    """
    list_display = ("id", "username", "email", "first_name", "last_name", "role", "is_staff", "is_active")
    list_filter = ("role", "is_staff", "is_active")
    search_fields = ("username", "email", "first_name", "last_name")
    ordering = ("id",)

    fieldsets = (
        ("Учётные данные", {"fields": ("username", "password")}),
        ("Персональные данные", {"fields": ("first_name", "last_name", "email")}),
        ("Роль", {"fields": ("role",)}),
        ("Права доступа", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Важные даты", {"fields": ("last_login", "date_joined")}),
    )

    add_fieldsets = (
        ("Создание пользователя", {
            "classes": ("wide",),
            "fields": ("username", "email", "role", "password1", "password2"),
        }),
    )


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "city", "street", "house", "phone", "email", "created_at")
    search_fields = ("city", "street", "house", "phone", "email", "user__email", "user__username")
    list_filter = ("city", "created_at")