# shop/models.py
from django.conf import settings
from django.db import models


class Shop(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="shop",
        verbose_name="пользователь-поставщик",
        blank=True,
        null=True,
    )
    name = models.CharField(max_length=200, verbose_name="название магазина")
    url = models.URLField(blank=True, null=True, verbose_name="ссылка")
    is_active = models.BooleanField(default=True, verbose_name="принимает заказы")

    class Meta:
        verbose_name = "Магазин"
        verbose_name_plural = "Магазины"

    def __str__(self) -> str:
        return self.name


class Category(models.Model):
    name = models.CharField(max_length=200, verbose_name="название категории")
    shops = models.ManyToManyField(Shop, related_name="categories", blank=True, verbose_name="магазины")

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="products", verbose_name="категория")
    name = models.CharField(max_length=200, verbose_name="наименование")
    description = models.TextField(blank=True, default="", verbose_name="описание")

    class Meta:
        verbose_name = "Товар"
        verbose_name_plural = "Товары"

    def __str__(self) -> str:
        return self.name


class ProductInfo(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="infos", verbose_name="товар")
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="products", verbose_name="магазин")

    name = models.CharField(max_length=200, blank=True, default="", verbose_name="название")
    quantity = models.PositiveIntegerField(default=0, verbose_name="количество")
    price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="цена")
    price_rrc = models.DecimalField(
        max_digits=12, decimal_places=2, verbose_name="рекомендуемая цена", null=True, blank=True
    )

    class Meta:
        verbose_name = "Позиция прайса"
        verbose_name_plural = "Позиции прайса"
        unique_together = ("product", "shop", "name")

    def __str__(self) -> str:
        return f"{self.product.name} ({self.shop.name})"


class Parameter(models.Model):
    name = models.CharField(max_length=200, unique=True, verbose_name="название характеристики")

    class Meta:
        verbose_name = "Характеристика"
        verbose_name_plural = "Характеристики"

    def __str__(self) -> str:
        return self.name


class ProductParameter(models.Model):
    product_info = models.ForeignKey(
        ProductInfo, on_delete=models.CASCADE, related_name="parameter_values", verbose_name="позиция прайса"
    )
    parameter = models.ForeignKey(Parameter, on_delete=models.CASCADE, verbose_name="характеристика")
    value = models.CharField(max_length=200, verbose_name="значение")

    class Meta:
        verbose_name = "Параметр товара"
        verbose_name_plural = "Параметры товаров"
        unique_together = ("product_info", "parameter")

    def __str__(self) -> str:
        return f"{self.parameter.name}={self.value}"