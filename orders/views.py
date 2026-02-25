from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction

from rest_framework import permissions, generics
from rest_framework.views import APIView
from rest_framework.response import Response

from shop.models import ProductInfo
from users.models import Contact
from .models import Order, OrderItem
from .serializers import OrderSerializer


class IsBuyer(permissions.BasePermission):
    """Доступ только для клиентов (buyer)."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == "buyer")


class IsSupplier(permissions.BasePermission):
    """Доступ только для поставщиков (supplier)."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == "supplier")


def get_or_create_basket(user) -> Order:
    """
    Возвращаем корзину пользователя или создаём новую.
    Корзина — это Order со статусом basket.
    """
    basket, _ = Order.objects.get_or_create(user=user, status=Order.STATUS_BASKET)
    return basket


class BasketView(APIView):
    """
    Корзина клиента.

    GET  /api/orders/basket  - получить текущую корзину
    POST /api/orders/basket  - добавить товар { "product_info": id, "quantity": N }
    """
    permission_classes = [IsBuyer]

    def get(self, request):
        basket = get_or_create_basket(request.user)
        return Response(OrderSerializer(basket).data)

    @transaction.atomic
    def post(self, request):
        basket = get_or_create_basket(request.user)

        product_info_id = request.data.get("product_info")
        qty_raw = request.data.get("quantity", 0)

        try:
            product_info_id = int(product_info_id)
            quantity = int(qty_raw)
        except (TypeError, ValueError):
            return Response({"error": "product_info must be int and quantity must be int"}, status=400)

        if quantity <= 0:
            return Response({"error": "quantity must be positive"}, status=400)

        try:
            info = ProductInfo.objects.select_related("shop", "product").get(id=product_info_id)
        except ProductInfo.DoesNotExist:
            return Response({"error": "product_info not found"}, status=404)

        if not info.shop.is_active:
            return Response({"error": "supplier is not accepting orders"}, status=400)

        # Добавляем позицию в корзину
        item, created = OrderItem.objects.get_or_create(
            order=basket,
            product_info=info,
            defaults={"quantity": quantity},
        )

        if not created:
            new_qty = item.quantity + quantity
            if info.quantity < new_qty:
                return Response({"error": "not enough quantity"}, status=400)
            item.quantity = new_qty
            item.save(update_fields=["quantity"])
        else:
            if info.quantity < quantity:
                return Response({"error": "not enough quantity"}, status=400)

        return Response(OrderSerializer(basket).data, status=200)


class BasketItemDeleteView(APIView):
    """
    Удаление позиции из корзины:
    DELETE /api/orders/basket/items/<item_id>
    """
    permission_classes = [IsBuyer]

    def delete(self, request, item_id: int):
        basket = get_or_create_basket(request.user)
        deleted, _ = OrderItem.objects.filter(order=basket, id=item_id).delete()
        if not deleted:
            return Response({"error": "item not found"}, status=404)
        return Response({"status": "deleted"})


class OrderConfirmView(APIView):
    """
    Подтверждение заказа:
    POST /api/orders/confirm  { "contact_id": 1 }
    """
    permission_classes = [IsBuyer]

    @transaction.atomic
    def post(self, request):
        basket = get_or_create_basket(request.user)

        basket_items = list(
            basket.items.select_related("product_info__product", "product_info__shop")
        )
        if not basket_items:
            return Response({"error": "basket is empty"}, status=400)

        contact_id = request.data.get("contact_id")
        try:
            contact_id = int(contact_id)
        except (TypeError, ValueError):
            return Response({"error": "contact_id must be int"}, status=400)

        try:
            contact = Contact.objects.get(id=contact_id, user=request.user)
        except Contact.DoesNotExist:
            return Response({"error": "contact not found"}, status=404)

        info_ids = [it.product_info_id for it in basket_items]
        infos = (
            ProductInfo.objects
            .select_for_update()
            .select_related("shop", "product")
            .filter(id__in=info_ids)
        )
        info_map = {i.id: i for i in infos}

        problems = []
        for it in basket_items:
            info = info_map.get(it.product_info_id)
            if not info:
                problems.append({"product_info": it.product_info_id, "error": "product_info not found"})
                continue
            if not info.shop.is_active:
                problems.append({"product_info": info.id, "error": "supplier is not accepting orders"})
                continue
            if info.quantity < it.quantity:
                problems.append({
                    "product_info": info.id,
                    "error": "not enough quantity",
                    "requested": it.quantity,
                    "available": info.quantity,
                })

        if problems:
            return Response({"error": "order cannot be confirmed", "details": problems}, status=400)

        # Списываем остатки
        for it in basket_items:
            info = info_map[it.product_info_id]
            info.quantity -= it.quantity
            info.save(update_fields=["quantity"])

        # Сохраняем контакт и переводим в статус подтверждён
        basket.contact = contact
        basket.status = Order.STATUS_CONFIRMED
        basket.save(update_fields=["contact", "status"])

        # Формируем тело письма
        lines = []
        for it in basket_items:
            info = info_map[it.product_info_id]
            lines.append(
                f"- {info.product.name} | {info.shop.name} | {it.quantity} x {info.price} = {it.total}"
            )

        body = (
            f"Заказ #{basket.id}\n"
            f"Сумма: {basket.total_sum}\n\n"
            f"Контакт:\n"
            f"{contact.last_name} {contact.first_name} {contact.middle_name}\n"
            f"{contact.phone}\n"
            f"{contact.city}, {contact.street}, {contact.house} {contact.building} {contact.structure}, кв. {contact.apartment}\n\n"
            + "\n".join(lines)
        )

        def _send_emails():
            # Клиенту
            send_mail(
                subject=f"Заказ #{basket.id} принят",
                message=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[request.user.email],
                fail_silently=True,
            )
            # Админу
            send_mail(
                subject=f"Новый заказ #{basket.id}",
                message=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.ADMIN_EMAIL],
                fail_silently=True,
            )

        transaction.on_commit(_send_emails)

        return Response(OrderSerializer(basket).data, status=200)


class OrderListView(generics.ListAPIView):
    """
    История заказов клиента:
    GET /api/orders
    """
    serializer_class = OrderSerializer
    permission_classes = [IsBuyer]

    def get_queryset(self):
        return (
            Order.objects.filter(user=self.request.user)
            .exclude(status=Order.STATUS_BASKET)
            .prefetch_related("items__product_info__product", "items__product_info__shop")
            .order_by("-created_at")
        )


class OrderDetailView(generics.RetrieveAPIView):
    """Детали заказа клиента: GET /api/orders/<id>"""
    serializer_class = OrderSerializer
    permission_classes = [IsBuyer]

    def get_queryset(self):
        return (
            Order.objects.filter(user=self.request.user)
            .exclude(status=Order.STATUS_BASKET)
            .prefetch_related("items__product_info__product", "items__product_info__shop")
        )


class SupplierOrdersView(generics.ListAPIView):
    """
    Заказы поставщика:
    GET /api/orders/supplier
    Поставщик видит только те заказы, где есть его позиции прайса.
    """
    serializer_class = OrderSerializer
    permission_classes = [IsSupplier]

    def get_queryset(self):
        shop_id = self.request.user.shop.id
        return (
            Order.objects.filter(
                status__in=[Order.STATUS_CONFIRMED, Order.STATUS_SENT, Order.STATUS_DONE],
                items__product_info__shop_id=shop_id,
            )
            .distinct()
            .prefetch_related("items__product_info__product", "items__product_info__shop")
            .order_by("-created_at")
        )

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["shop_id"] = self.request.user.shop.id
        return ctx


class AdminOnly(permissions.BasePermission):
    """Доступ только администратору (is_staff=True)."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)


class OrderStatusUpdateView(APIView):
    """
    PATCH /api/orders/<id>/status {"status": "sent"}
    Изменение статуса заказа.
    """
    permission_classes = [AdminOnly]

    def patch(self, request, order_id: int):
        status_value = request.data.get("status")
        if status_value not in dict(Order.STATUS_CHOICES):
            return Response({"error": "invalid status"}, status=400)

        try:
            order = Order.objects.get(id=order_id)
        except Order.DoesNotExist:
            return Response({"error": "order not found"}, status=404)

        order.status = status_value
        order.save(update_fields=["status"])
        return Response(OrderSerializer(order).data)