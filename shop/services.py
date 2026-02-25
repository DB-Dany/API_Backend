# shop/services.py
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any, Dict, Tuple, Union, Optional

from django.db import transaction

from .models import Shop, Category, Product, ProductInfo, Parameter, ProductParameter


def validate_yaml_payload(data: object) -> dict:
    """
    Валидация структуры YAML.
    Если структура неверная — выбрасываем ValueError с понятным текстом.
    """
    if not isinstance(data, dict):
        raise ValueError("YAML должен содержать объект (словарь) верхнего уровня")

    required_top_keys = ("shop", "categories", "goods")
    for key in required_top_keys:
        if key not in data:
            raise ValueError(f"В YAML отсутствует обязательный ключ '{key}'")

    if not isinstance(data["categories"], list):
        raise ValueError("Ключ 'categories' должен быть списком")

    if not isinstance(data["goods"], list):
        raise ValueError("Ключ 'goods' должен быть списком")

    for idx, c in enumerate(data["categories"]):
        if not isinstance(c, dict):
            raise ValueError(f"categories[{idx}] должен быть объектом (словарём)")
        if "id" not in c or "name" not in c:
            raise ValueError(f"categories[{idx}] должен содержать ключи 'id' и 'name'")

    for idx, g in enumerate(data["goods"]):
        if not isinstance(g, dict):
            raise ValueError(f"goods[{idx}] должен быть объектом (словарём)")
        for k in ("name", "category", "price", "quantity"):
            if k not in g:
                raise ValueError(f"goods[{idx}] должен содержать ключ '{k}'")
        if "parameters" in g and g["parameters"] is not None and not isinstance(g["parameters"], dict):
            raise ValueError(f"goods[{idx}].parameters должен быть объектом (словарём)")

    return data


def _to_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _to_decimal(value: Any, default: Decimal = Decimal("0")) -> Decimal:
    """
    Аккуратно приводим price/price_rrc к Decimal.
    Работает и для int/float/str.
    """
    if value is None or value == "":
        return default
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return default


@transaction.atomic
def import_from_yaml_data(
    data: dict,
    supplier_user,
    with_stats: bool = False
) -> Union[Shop, Tuple[Shop, Dict[str, Any]]]:
    """
    Импорт прайса из dict (используется API-роутом /api/shop/update и командой import_yaml).

    Ключевое исправление:
    ✅ НЕ удаляем ProductInfo магазина (иначе можно снести позиции в уже оформленных заказах).
    Вместо этого:
      - обновляем существующие позиции (update),
      - создаём отсутствующие (create),
      - позиции, которых больше нет в YAML, помечаем как недоступные: quantity=0.
    """
    data = validate_yaml_payload(data)

    shop_name = (data.get("shop") or supplier_user.email or "Shop").strip()

    shop, _ = Shop.objects.get_or_create(
        user=supplier_user,
        defaults={"name": shop_name},
    )
    if shop.name != shop_name:
        shop.name = shop_name
        shop.save(update_fields=["name"])

    # --- Статистика импорта ---
    stats: Dict[str, Any] = {
        "shop_id": shop.id,
        "shop_name": shop.name,
        "categories_seen": 0,
        "goods_seen": 0,
        "product_infos_created": 0,
        "product_infos_updated": 0,
        "product_infos_disabled": 0,
        "parameters_written": 0,
    }

    # --- Категории ---
    cat_map: Dict[int, Category] = {}
    categories = data.get("categories", []) or []
    stats["categories_seen"] = len(categories)

    for c in categories:
        cid = _to_int(c.get("id"))
        cname = str(c.get("name") or "").strip()
        if not cname:
            continue

        # Чтобы не падать, даже если в БД внезапно появились дубликаты
        category = Category.objects.filter(name=cname).first()
        if not category:
            category = Category.objects.create(name=cname)

        category.shops.add(shop)
        if cid:
            cat_map[cid] = category

    goods = data.get("goods", []) or []
    stats["goods_seen"] = len(goods)

    seen_info_ids: list[int] = []

    for g in goods:
        # Категория по id из YAML
        cat_obj: Optional[Category] = None
        cat_id = _to_int(g.get("category"))
        if cat_id and cat_id in cat_map:
            cat_obj = cat_map[cat_id]
        if not cat_obj:
            # fallback по имени, если вдруг category пришла строкой
            cat_obj = Category.objects.filter(name=str(g.get("category"))).first()

        if not cat_obj:
            cat_obj = Category.objects.filter(name="Без категории").first()
            if not cat_obj:
                cat_obj = Category.objects.create(name="Без категории")
            cat_obj.shops.add(shop)

        # Товар
        product_name = str(g.get("name") or "").strip()
        if not product_name:
            continue

        product, _ = Product.objects.get_or_create(
            name=product_name,
            category=cat_obj,
            defaults={"description": str(g.get("description") or "")},
        )
        desc = g.get("description")
        if desc and product.description != desc:
            product.description = str(desc)
            product.save(update_fields=["description"])

        # В ProductInfo.name храним model/артикул
        info_name = str(g.get("model") or "").strip()

        price = _to_decimal(g.get("price"), default=Decimal("0"))
        price_rrc = _to_decimal(g.get("price_rrc"), default=price)
        qty = _to_int(g.get("quantity"), default=0)

        # Ищем существующие ProductInfo (бывает, что в базе могли появиться дубликаты)
        info_qs = ProductInfo.objects.filter(product=product, shop=shop, name=info_name).order_by("id")
        if info_qs.exists():
            # обновляем ВСЕ совпадения, чтобы старые id в заказах тоже показывали актуальные данные
            updated = info_qs.update(price=price, price_rrc=price_rrc, quantity=qty)
            stats["product_infos_updated"] += updated

            ids = list(info_qs.values_list("id", flat=True))
            seen_info_ids.extend(ids)

            # Обновляем параметры хотя бы для первой записи (и синхронизируем дубликаты тоже)
            params = g.get("parameters", {}) or {}
            for info_id in ids:
                ProductParameter.objects.filter(product_info_id=info_id).delete()
                for pname, pval in params.items():
                    param, _ = Parameter.objects.get_or_create(name=str(pname))
                    ProductParameter.objects.create(
                        product_info_id=info_id,
                        parameter=param,
                        value=str(pval),
                    )
                    stats["parameters_written"] += 1
        else:
            info = ProductInfo.objects.create(
                product=product,
                shop=shop,
                name=info_name,
                price=price,
                price_rrc=price_rrc,
                quantity=qty,
            )
            stats["product_infos_created"] += 1
            seen_info_ids.append(info.id)

            params = g.get("parameters", {}) or {}
            for pname, pval in params.items():
                param, _ = Parameter.objects.get_or_create(name=str(pname))
                ProductParameter.objects.create(
                    product_info=info,
                    parameter=param,
                    value=str(pval),
                )
                stats["parameters_written"] += 1

    # Позиции, которых больше нет в YAML -> quantity=0 (не удаляем!)
    disabled = (
        ProductInfo.objects
        .filter(shop=shop)
        .exclude(id__in=seen_info_ids)
        .update(quantity=0)
    )
    stats["product_infos_disabled"] = disabled

    return (shop, stats) if with_stats else shop