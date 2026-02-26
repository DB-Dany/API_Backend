from __future__ import annotations

from celery import shared_task
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail


User = get_user_model()


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def send_registration_email(self, user_id: int) -> None:
    """
    Отправка письма о регистрации через Celery
    """
    user = User.objects.get(id=user_id)
    send_mail(
        subject="Регистрация в сервисе закупок",
        message="Вы успешно зарегистрировались в сервисе.",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )
