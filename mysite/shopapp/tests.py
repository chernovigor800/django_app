from string import ascii_letters
from random import choices
from django.contrib.auth.models import User, Permission

from django.test import TestCase
from django.urls import reverse
from django.conf import settings
from shopapp.utils import add_two_numbers

from shopapp.models import Product, Order


class AddTwoNumbersTestCase(TestCase):
    def test_add_two_numbers(self):
        result = add_two_numbers(2, 3)
        self.assertEqual(result, 5)


class ProductCreateViewTestCase(TestCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_superuser(
            username='admin',
            password='adminpass'
        )
        self.client.login(username='admin', password='adminpass')
        self.product_name = "".join(choices(ascii_letters, k=10))
        Product.objects.filter(name=self.product_name).delete()

        self.product_data = {
                "name": self.product_name,
                "price": "123.45",
                "description": "A good table",
                "discount": "10"
            }


    def test_create_product(self):
        response = self.client.post(reverse("shopapp:create_product"), self.product_data)
        self.assertRedirects(response, reverse("shopapp:products_list"))
        self.assertEqual(Product.objects.count(), 1)
        self.assertTrue(
            Product.objects.filter(name=self.product_name).exists()
        )


class ProductDetailViewTestCase(TestCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_superuser(
            username='admin',
            password='adminpass'
        )
        self.client.login(username='admin', password='adminpass')
        self.product = Product.objects.create(name="Best Product", created_by=self.user)

    def test_get_product_and_check_content(self):
        response = self.client.get(
            reverse(
                "shopapp:product_details",
                kwargs={"pk": self.product.pk})
        )
        self.assertContains(response, self.product.name)


class ProductListViewTestCase(TestCase):
    fixtures = [
        'auth-fixture.json',
        'product-fixture.json',
    ]

    def setUp(self):
        super().setUp()
        self.client.login(username='admin', password='adminpass')

    def test_products(self):
        response = self.client.get(reverse("shopapp:products_list"))
        self.assertQuerySetEqual(
            qs=Product.objects.filter(archived=False).all(),
            values=(p.pk for p in response.context["products"]),
            transform=lambda p: p.pk
        )
        self.assertTemplateUsed(response, 'shopapp/products-list.html')

        # products = Product.objects.filter(archived=False).all()
        # products_ = response.context["products"]
        # for p, p_ in zip(products, products_):
        #     self.assertEqual(p.pk, p_.pk)


class OrderListViewTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        # cls.credentials = dict(username="bob_test", password="qwerty")
        cls.user = User.objects.create_user(username="bob_test", password="qwerty")

    @classmethod
    def tearDownClass(cls):
        cls.user.delete()

    def setUp(self):
        self.client.force_login(self.user)
        # self.client.login(**self.credentials)

    def test_orders_view(self):
        response = self.client.get(reverse("shopapp:orders_list"))
        self.assertContains(response, "Orders")

    def test_orders_view_not_authenticated(self):
        self.client.logout()
        response = self.client.get(reverse("shopapp:orders_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(str(settings.LOGIN_URL), response.url)


class ProductsExportViewTestCase(TestCase):
    fixtures = [
        'auth-fixture.json',
        'product-fixture.json',
    ]

    def test_get_products_view(self):
        response = self.client.get(
            reverse("shopapp:products-export"),
        )
        self.assertEqual(response.status_code, 200)
        products = Product.objects.order_by("pk").all()
        expected_data = [
            {
                "pk": product.pk,
                "name": product.name,
                "price": str(product.price),
                "archived": product.archived,
            }
            for product in products
        ]
        products_data = response.json()
        self.assertEqual(
            products_data["products"],
            expected_data,
        )


class OrderDetailViewTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Создаем пользователя с разрешениями
        cls.user = User.objects.create_user(username='test_user', password='testpass')
        permission = Permission.objects.get(codename='view_order')
        cls.user.user_permissions.add(permission)

    @classmethod
    def tearDownClass(cls):
        cls.user.delete()
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        # Логин и создание заказа
        self.client.login(username='test_user', password='testpass')
        self.order = Order.objects.create(
            delivery_adress="ul Bolshaya, d 3",
            promocode="SAVE10",
            user=self.user
        )

    def tearDown(self):
        self.order.delete()
        super().tearDown()

    def test_order_details(self):
        response = self.client.get(
            reverse("shopapp:order_details", kwargs={"pk": self.order.pk})
        )

        # Проверяем статус
        self.assertEqual(response.status_code, 200)

        # Проверяем адрес в теле ответа
        self.assertContains(response, "ul Bolshaya, d 3")

        # Проверяем промокод в теле ответа
        self.assertContains(response, "SAVE10")

        # Проверяем контекст (тот же заказ по pk)
        self.assertEqual(response.context['object'].pk, self.order.pk)


class OrdersExportViewTestCase(TestCase):
    fixtures = [
        'auth-fixture.json',
        'product-fixture.json',
        'order-fixture.json',
    ]

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Создаем staff пользователя
        cls.staff_user = User.objects.create_user(
            username='staffuser',
            password='testpass',
            is_staff=True  # необходимый уровень доступа
        )

    @classmethod
    def tearDownClass(cls):
        cls.staff_user.delete()  # удаление пользователя
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        # Вход пользователя для каждого теста
        self.client.login(username='staffuser', password='testpass')

    def test_orders_export(self):
        response = self.client.get(reverse("shopapp:orders-export"))

        self.assertEqual(response.status_code, 200)

        orders = Order.objects.order_by("pk").all()
        expected_data = [
            {
                "pk": order.pk,
                "delivery_adress": order.delivery_adress,
                "promocode": order.promocode or "",
                "user": order.user.pk,
                "products": [p.pk for p in order.products.all()]
            }
            for order in orders
        ]

        data = response.json()
        self.assertEqual(data["orders"], expected_data)
