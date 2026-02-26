from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
import yaml

from shop.services import import_from_yaml_data

User = get_user_model()


class Command(BaseCommand):
    """
    Команда для импорта прайса из YAML в БД.

    Пример запуска:
    python manage.py import_yaml shop1.yaml --supplier_email supplier@example.com

    Зачем нужна:
    - быстро загрузить каталог в базу без HTTP-запросов
    - удобно для отладки и наполнения тестовыми данными
    """
    help = "Import goods from YAML file for supplier user"

    def add_arguments(self, parser):
        # Путь до YAML файла
        parser.add_argument("yaml_path", type=str)
        # Email пользователя-поставщика (role='supplier'), которому принадлежит магазин
        parser.add_argument("--supplier_email", type=str, required=True)

    def handle(self, *args, **options):
        yaml_path = options["yaml_path"]
        email = options["supplier_email"]

        # 1) Получаем пользователя поставщика
        supplier = User.objects.get(email=email)

        # 2) Читаем YAML файл с диска (в отличие от API-метода, который принимает файл из запроса)
        with open(yaml_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        # 3) Импортируем данные в БД
        shop, stats = import_from_yaml_data(data=data, supplier_user=supplier, with_stats=True)

        # 4) Печатаем статистику импорта
        self.stdout.write(self.style.SUCCESS(
            f"Imported for shop: {shop.name}. "
            f"Goods: {stats['goods_seen']}, "
            f"Created: {stats['product_infos_created']}, "
            f"Updated: {stats['product_infos_updated']}, "
            f"Disabled: {stats['product_infos_disabled']}, "
            f"Params: {stats['parameters_written']}"
        ))