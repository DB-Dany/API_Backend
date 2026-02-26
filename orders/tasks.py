from __future__ import annotations

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from .models import Order


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def send_order_emails(self, order_id: int) -> None:
    """
    Отправка писем о подтверждении заказа (клиенту + администратору).
    """
    order = (
        Order.objects
        .select_related("user", "contact")
        .prefetch_related("items__product_info__product", "items__product_info__shop")
        .get(id=order_id)
    )

    lines = []
    for it in order.items.all():
        lines.append(
            f"- {it.product_info.product.name} | {it.product_info.shop.name} | "
            f"{it.quantity} x {it.product_info.price} = {it.total}"
        )

    contact = order.contact
    contact_block = ""
    if contact:
        contact_block = (
            f"\n\nКонтакт:\n"
            f"{contact.last_name} {contact.first_name} {contact.middle_name}\n"
            f"{contact.phone}\n"
            f"{contact.city}, {contact.street}, {contact.house} {contact.building} {contact.structure}, кв. {contact.apartment}\n"
        )

    body = (
        f"Заказ #{order.id}\n"
        f"Сумма: {order.total_sum}\n"
        + contact_block
        + "\n".join(lines)
    )

    # Клиенту
    send_mail(
        subject=f"Заказ #{order.id} принят",
        message=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[order.user.email],
        fail_silently=True,
    )

    # Администратору
    send_mail(
        subject=f"Новый заказ #{order.id}",
        message=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[settings.ADMIN_EMAIL],
        fail_silently=True,
    )
