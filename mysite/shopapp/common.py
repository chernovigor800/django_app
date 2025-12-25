from csv import DictReader
from decimal import Decimal
from io import TextIOWrapper
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime
from shopapp.models import Product, Order


def to_decimal(value):
    if not value or value.strip() == '':
        return Decimal('0')
    clean = str(value).strip().replace(',', '.').replace(' ', '')
    try:
        return Decimal(clean)
    except:
        return Decimal('0')


def save_csv_products(file, encoding='utf-8'):
    csv_file = TextIOWrapper(file, encoding=encoding)
    reader = DictReader(csv_file)

    products = []
    products_data = []

    for row_num, row in enumerate(reader, start=2):
        try:
            product = Product(
                name=row['name'].strip(),
                description=row['description'].strip(),
                price=to_decimal(row['price']),
                discount=to_decimal(row['discount'])
            )
            products.append(product)
            products_data.append({
                'name': product.name,
                'description': product.description,
                'price': str(product.price),
                'discount': str(product.discount)
            })
        except KeyError as e:
            print(f"Row {row_num}: missing field {e}")
            continue

    Product.objects.bulk_create(products, ignore_conflicts=True)
    return products_data


def save_csv_orders(file, encoding='utf-8'):
    csv_file = TextIOWrapper(file, encoding=encoding)
    reader = DictReader(csv_file)

    created_orders = []  # 🔥 Список СОЗДАННЫХ заказов!

    for row_num, row in enumerate(reader, start=2):
        try:
            # User
            user = None
            user_id = row.get('user_id')
            if user_id and user_id.strip():
                user = User.objects.filter(id=int(user_id)).first()

            # Date
            created_at = timezone.now()
            if row.get('created_at'):
                try:
                    date_str = row['created_at'].strip()
                    created_at = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                except:
                    pass

            # 🔥 1. Создаём заказ
            order = Order.objects.create(
                delivery_adress=row['delivery_adress'].strip(),
                promocode=row['promocode'].strip(),
                user=user,
                created_at=created_at
            )
            print(f"✅ Order {order.id}: {row['delivery_adress']}")

            # 🔥 2. СРАЗУ добавляем продукты (НЕ храним mapping!)
            product_ids_str = row.get('product_ids', '').strip().strip('"')  # Убираем кавычки!
            product_ids = [int(pid.strip()) for pid in product_ids_str.split(',') if pid.strip().isdigit()]
            print(f"   CSV: '{product_ids_str}' → {product_ids}")

            for product_id in product_ids:
                try:
                    product = Product.objects.get(id=product_id)
                    order.products.add(product)
                    print(f"   → ✅ Added {product_id}")
                except Product.DoesNotExist:
                    print(f"   → ❌ Product {product_id} NOT FOUND")

            created_orders.append(order)

        except Exception as e:
            print(f"❌ Row {row_num}: {e}")
            continue

    print(f"✅ TOTAL: {len(created_orders)} orders!")
    return [{'id': o.id, 'products': list(o.products.values_list('id', flat=True))} for o in created_orders]