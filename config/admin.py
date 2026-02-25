from django.contrib import admin
from django_rest_passwordreset.models import ResetPasswordToken


class ResetPasswordTokenAdmin(admin.ModelAdmin):
    """
    Переопределяем отображение модели в админке
    """
    list_display = ("user", "key", "created_at", "ip_address", "user_agent")
    search_fields = ("user__email", "user__username", "key")
    readonly_fields = ("user", "key", "created_at", "ip_address", "user_agent")


# Перерегистрируем модель с нашим админ-классом
admin.site.unregister(ResetPasswordToken)
admin.site.register(ResetPasswordToken, ResetPasswordTokenAdmin)

# Меняем заголовки модели
ResetPasswordToken._meta.verbose_name = "Токен восстановления пароля"
ResetPasswordToken._meta.verbose_name_plural = "Токены восстановления пароля"