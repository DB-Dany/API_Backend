from django.apps import AppConfig


class PasswordResetRusConfig(AppConfig):
    """
    AppConfig-обёртка для стороннего приложения django-rest-passwordreset.
    Изменяем названия приложений в админке Django на русский язык.
    """
    default_auto_field = "django.db.models.BigAutoField"

    # Имя реального приложения
    name = "django_rest_passwordreset"

    # Русское имя приложения для админки
    verbose_name = "Восстановление пароля"
