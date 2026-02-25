# shop/views.py
import yaml
from yaml import YAMLError

from rest_framework import generics, permissions, filters, serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser

from django_filters.rest_framework import DjangoFilterBackend

from .models import ProductInfo, Shop
from .serializers import ProductInfoSerializer, ShopSerializer
from .services import import_from_yaml_data


class ProductListView(generics.ListAPIView):
    """
    GET /api/shop/products

    Поиск/фильтры:
      - search=...        (по названию/описанию/поставщику)
      - supplier=...      (по названию поставщика)
      - category=...      (по названию категории)
      - price_min, price_max
      - ordering=price|quantity|price_rrc

    Важно: отдаём ProductInfo, т.к. цена/остаток зависят от конкретного магазина.
    """
    queryset = (
        ProductInfo.objects
        .select_related("product", "shop", "product__category")
        .prefetch_related("parameter_values__parameter")
    )
    serializer_class = ProductInfoSerializer
    permission_classes = [permissions.AllowAny]

    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["product__name", "product__description", "shop__name"]
    ordering_fields = ["price", "quantity", "price_rrc"]

    def get_queryset(self):
        qs = super().get_queryset()

        # ✅ Показываем только доступные позиции:
        # - магазин принимает заказы
        # - остаток > 0
        qs = qs.filter(shop__is_active=True, quantity__gt=0)

        supplier = self.request.query_params.get("supplier")
        if supplier:
            qs = qs.filter(shop__name__icontains=supplier)

        category = self.request.query_params.get("category")
        if category:
            qs = qs.filter(product__category__name__icontains=category)

        price_min = self.request.query_params.get("price_min")
        if price_min:
            qs = qs.filter(price__gte=price_min)

        price_max = self.request.query_params.get("price_max")
        if price_max:
            qs = qs.filter(price__lte=price_max)

        return qs


class ProductDetailView(generics.RetrieveAPIView):
    """GET /api/shop/products/<id> — получить конкретную позицию прайса по id."""
    queryset = (
        ProductInfo.objects
        .select_related("product", "shop", "product__category")
        .prefetch_related("parameter_values__parameter")
    )
    serializer_class = ProductInfoSerializer
    permission_classes = [permissions.AllowAny]


class SupplierOnly(permissions.BasePermission):
    """Доступ только поставщикам (role='supplier')."""

    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated and getattr(request.user, "role", None) == "supplier"
        )


class ShopStatePayloadSerializer(serializers.Serializer):
    is_active = serializers.BooleanField()


class ShopStateView(APIView):
    """
    POST /api/shop/state  {"is_active": true/false}

    Поставщик включает/выключает приём заказов.
    """
    permission_classes = [SupplierOnly]

    def post(self, request):
        payload = ShopStatePayloadSerializer(data=request.data)
        payload.is_valid(raise_exception=True)

        # На всякий случай создаём магазин, если поставщик ещё не загружал прайс
        shop, _ = Shop.objects.get_or_create(
            user=request.user,
            defaults={"name": request.user.email},
        )

        shop.is_active = payload.validated_data["is_active"]
        shop.save(update_fields=["is_active"])
        return Response(ShopSerializer(shop).data)


class ShopUpdateView(APIView):
    """
    POST /api/shop/update

    Поставщик загружает YAML (multipart/form-data, поле "file").
    Импортируем без сохранения на диск.

    ✅ Возвращаем статистику: сколько товаров/позиций/характеристик загружено.
    """
    permission_classes = [SupplierOnly]
    parser_classes = [MultiPartParser]

    def post(self, request):
        if "file" not in request.data:
            return Response({"error": "file is required"}, status=400)

        f = request.data["file"]

        # 1) Читаем байты
        try:
            raw_bytes: bytes = f.read()
        except Exception:
            return Response({"error": "Не удалось прочитать файл"}, status=400)

        # 2) Декодируем UTF-8
        try:
            text = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            return Response({"error": "Файл должен быть в кодировке UTF-8"}, status=400)

        # 3) Парсим YAML
        try:
            data = yaml.safe_load(text)
        except YAMLError as e:
            return Response({"error": f"Некорректный YAML: {e}"}, status=400)

        # 4) Импорт + статистика
        try:
            _shop, stats = import_from_yaml_data(data=data, supplier_user=request.user, with_stats=True)
        except (ValueError, KeyError) as e:
            return Response({"error": str(e)}, status=400)

        return Response({"status": "ok", "stats": stats})