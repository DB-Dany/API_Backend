from rest_framework import serializers
from .models import ProductInfo, ProductParameter, Shop


class ProductParameterSerializer(serializers.ModelSerializer):
    """Сериализатор одной характеристики товара."""
    name = serializers.CharField(source="parameter.name")

    class Meta:
        model = ProductParameter
        fields = ("name", "value")


class ProductInfoSerializer(serializers.ModelSerializer):
    """
    Сериализатор для выдачи товаров в каталоге.

    Отдаём:
    - наименование/описание (из Product)
    - поставщик (Shop)
    - характеристики (из ProductParameter)
    - цена/количество (из ProductInfo)
    """
    product_name = serializers.CharField(source="product.name")
    product_description = serializers.CharField(source="product.description")
    supplier = serializers.CharField(source="shop.name")
    category = serializers.CharField(source="product.category.name")

    characteristics = ProductParameterSerializer(source="parameter_values", many=True)

    class Meta:
        model = ProductInfo
        fields = (
            "id",
            "product_name",
            "product_description",
            "category",
            "supplier",
            "name",           # model/артикул
            "price",
            "price_rrc",
            "quantity",
            "characteristics",
        )


class ShopSerializer(serializers.ModelSerializer):
    """Короткий сериализатор магазина (для /state)."""

    class Meta:
        model = Shop
        fields = ("id", "name", "url", "is_active")
