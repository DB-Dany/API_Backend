from django.conf import settings
from django.db import models

from shop.models import ProductInfo
from users.models import Contact


class Order(models.Model):
    """
    Заказ.
    - Order со статусом "basket" — это корзина (черновик), в неё кладём товары до подтверждения.
    - После подтверждения корзина становится заказом (status="confirmed").
    """

    STATUS_BASKET = "basket"
    STATUS_CONFIRMED = "confirmed"
    STATUS_SENT = "sent"
    STATUS_DONE = "done"

    STATUS_CHOICES = [
        (STATUS_BASKET, "Корзина"),
        (STATUS_CONFIRMED, "Подтверждён"),
        (STATUS_SENT, "Отправлен"),
        (STATUS_DONE, "Завершён"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="orders",
        verbose_name="пользователь",
    )
    status = models.CharField(
        verbose_name="статус",
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_BASKET,
    )
    contact = models.ForeignKey(
        Contact,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="контакт доставки",
    )
    created_at = models.DateTimeField(verbose_name="дата создания", auto_now_add=True)

    class Meta:
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы"

    @property
    def total_sum(self) -> int:
        """
        Итоговая сумма заказа.
        """
        items = self.items.select_related("product_info").all()
        return sum(i.total for i in items)


class OrderItem(models.Model):
    """
    Позиция заказа: конкретная позиция прайса (ProductInfo) + количество.
    - ProductInfo уже содержит цену/остаток и привязан к магазину,
      поэтому в корзине можно держать товары из разных магазинов.
    """

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="заказ",
    )
    product_info = models.ForeignKey(
        ProductInfo,
        on_delete=models.CASCADE,
        verbose_name="позиция прайса",
    )
    quantity = models.PositiveIntegerField(verbose_name="количество")

    class Meta:
        verbose_name = "Позиция заказа"
        verbose_name_plural = "Позиции заказа"

    @property
    def total(self) -> int:
        return self.quantity * self.product_info.price
