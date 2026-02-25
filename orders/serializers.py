from rest_framework import serializers
from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    """
    Сериализация позиции заказа:
    - product: название товара
    - supplier: название магазина
    - price: цена
    - sum: стоимость позиции (quantity * price)
    """
    product = serializers.CharField(source="product_info.product.name", read_only=True)
    supplier = serializers.CharField(source="product_info.shop.name", read_only=True)
    price = serializers.DecimalField(source="product_info.price", max_digits=12, decimal_places=2, read_only=True)
    sum = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = ("id", "product_info", "product", "supplier", "price", "quantity", "sum")

    def get_sum(self, obj):
        return obj.total


class OrderSerializer(serializers.ModelSerializer):
    """
    Сериализатор заказа.
    - Если заказ смотрит поставщик, мы передаём shop_id через context
      и отдаем только позиции этого поставщика.
    """
    items = serializers.SerializerMethodField()
    total_sum = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ("id", "created_at", "status", "contact", "total_sum", "items")

    def get_total_sum(self, obj):
        shop_id = self.context.get("shop_id")
        if shop_id:
            items = obj.items.filter(product_info__shop_id=shop_id).select_related("product_info")
            return sum(i.total for i in items)
        return obj.total_sum

    def get_items(self, obj):
        shop_id = self.context.get("shop_id")
        qs = obj.items.all().select_related("product_info__shop", "product_info__product")
        if shop_id:
            qs = qs.filter(product_info__shop_id=shop_id)
        return OrderItemSerializer(qs, many=True).data