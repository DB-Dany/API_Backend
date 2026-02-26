from django.contrib import admin

from .models import (
    Shop,
    Category,
    Product,
    ProductInfo,
    Parameter,
    ProductParameter,
)


@admin.register(Shop)
class ShopAdmin(admin.ModelAdmin):
    """
    Админка для поставщиков
    """

    list_display = ("id", "name", "url", "user", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "user__email", "user__username")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Админка для категорий
    """

    list_display = ("id", "name")
    search_fields = ("name",)
    filter_horizontal = ("shops",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    """
    Админка для карточек товара
    """

    list_display = ("id", "name", "category")
    search_fields = ("name",)
    list_filter = ("category",)


@admin.register(ProductInfo)
class ProductInfoAdmin(admin.ModelAdmin):
    """
    Админка для позиции прайса поставщика
    """

    list_display = ("id", "product", "shop", "name", "price", "price_rrc", "quantity")
    list_filter = ("shop",)
    search_fields = ("product__name", "shop__name", "name")


@admin.register(Parameter)
class ParameterAdmin(admin.ModelAdmin):
    """
    Админка для справочника названий характеристик
    """

    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(ProductParameter)
class ProductParameterAdmin(admin.ModelAdmin):
    """
    Админка для значений характеристик товара
    """

    list_display = ("id", "product_info", "parameter", "value")
    search_fields = ("parameter__name", "value", "product_info__product__name")
