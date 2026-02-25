from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Кастомный пользователь проекта.

    role:
      - buyer    (клиент/покупатель)
      - supplier (поставщик)
    """
    ROLE_BUYER = "buyer"
    ROLE_SUPPLIER = "supplier"
    ROLE_CHOICES = [
        (ROLE_BUYER, "Покупатель"),
        (ROLE_SUPPLIER, "Поставщик"),
    ]

    role = models.CharField(
        verbose_name="роль",
        max_length=20,
        choices=ROLE_CHOICES,
        default=ROLE_BUYER,
    )

    # Email делаем уникальным, чтобы логиниться по email
    email = models.EmailField(verbose_name="электронная почта", unique=True)

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self) -> str:
        return self.email or self.username


class Contact(models.Model):
    """Контакт/адрес доставки пользователя (для оформления заказов)."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="contacts",
        verbose_name="пользователь",
    )

    last_name = models.CharField(verbose_name="фамилия", max_length=100)
    first_name = models.CharField(verbose_name="имя", max_length=100)
    middle_name = models.CharField(verbose_name="отчество", max_length=100, blank=True, default="")

    email = models.EmailField(verbose_name="электронная почта")
    phone = models.CharField(verbose_name="телефон", max_length=50)

    city = models.CharField(verbose_name="город", max_length=100)
    street = models.CharField(verbose_name="улица", max_length=100)
    house = models.CharField(verbose_name="дом", max_length=20)

    building = models.CharField(verbose_name="корпус", max_length=20, blank=True, default="")
    structure = models.CharField(verbose_name="строение", max_length=20, blank=True, default="")
    apartment = models.CharField(verbose_name="квартира", max_length=20, blank=True, default="")

    created_at = models.DateTimeField(verbose_name="дата создания", auto_now_add=True)

    class Meta:
        verbose_name = "Контакт доставки"
        verbose_name_plural = "Контакты доставки"

    def __str__(self) -> str:
        return f"{self.city}, {self.street}, {self.house}"
