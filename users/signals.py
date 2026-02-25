from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model

User = get_user_model()


@receiver(post_save, sender=User)
def ensure_shop_for_supplier(sender, instance: User, created: bool, **kwargs):
    """
    Если создан пользователь-поставщик, создаём связанную сущность Shop,
    чтобы request.user.shop всегда существовал.
    """
    if not created:
        return

    if instance.role != "supplier":
        return

    from shop.models import Shop

    Shop.objects.get_or_create(
        user=instance,
        defaults={"name": instance.email},
    )