"""
В этом модуле лежат различные наборы представлений.

Разные view интернет-магазина. по товарам, заказам и т.д.
"""
import logging
from csv import DictWriter
from io import TextIOWrapper
from timeit import default_timer

from django.core import serializers
from django.core.cache import cache
from django.views.decorators.cache import cache_page
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.request import Request

from django.contrib.auth.decorators import user_passes_test
from django.utils.decorators import method_decorator
from django.contrib.auth.models import Group, User
from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    PermissionRequiredMixin,
    UserPassesTestMixin
)

from django.contrib.syndication.views import Feed

from django.http import HttpRequest, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import (
    ListView,
    DetailView,
    CreateView,
    UpdateView,
    DeleteView
)
from rest_framework.response import Response
from urllib3.filepost import writer

from .common import save_csv_products, save_csv_orders
from .models import Product, Order, ProductImage
from .forms import GroupForm, OrderForm, ProductForm

from rest_framework.viewsets import ModelViewSet
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.parsers import MultiPartParser, FormParser
from django_filters.rest_framework import DjangoFilterBackend
from .serializers import ProductSerializer, OrderSerializer
from drf_spectacular.utils import extend_schema, OpenApiResponse


log = logging.getLogger(__name__)


@extend_schema(description="Product views CRUD")
class ProductViewSet(ModelViewSet):
    """
    Набор представлений для действий над Product
    Полный CRUD для сущностец товара
    """
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    filter_backends = [
        SearchFilter,
        OrderingFilter,
    ]
    search_fields = [
        "name",
        "description",
    ]
    ordering_fields = [
        "name",
        "price",
        "discount",
    ]

    @method_decorator(cache_page(60))
    def list(self, *args, **kwargs):
        print("Hello products list test cache")
        return super().list(*args, **kwargs)

    @extend_schema(
        summary="Get one product by ID",
        description="Retrieves **product**, returns 404 if not found",
        responses= {
            200: ProductSerializer,
            404: OpenApiResponse(description="Empty response, product by ID not found."),
        }
    )
    def retrieve(self, *args, **kwargs):
        return super().retrieve(*args, **kwargs)

    @action(methods=["get"], detail=False)
    def download_csv(self, request: Request):

        response = HttpResponse(content_type="text/csv")
        filename = "products-export.csv"
        response["Content-Disposition"] = f"attachment; filename={filename}"
        queryset = self.filter_queryset(self.get_queryset())
        fields = [
            "name",
            "description",
            "price",
            "discount",
        ]
        queryset = queryset.only(*fields)
        writer = DictWriter(response, fieldnames=fields)
        writer.writeheader()

        for product in queryset:
            writer.writerow({
                field: getattr(product, field)
                for field in fields
            })
        return response

    @action(
        detail=False,
        methods=["post"],
        parser_classes=[MultiPartParser, FormParser],
    )
    def upload_csv(self, request: Request):
        if 'file' not in request.FILES:
            return Response({'error': 'No file'}, status=400)

        products_data = save_csv_products(
            request.FILES["file"].file,
            encoding=request.encoding or 'utf-8'
        )

        return Response({
            'status': 'success',
            'imported': len(products_data),
            'products': products_data
        })


class OrderViewSet(ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    filter_backends = [
        DjangoFilterBackend,
        OrderingFilter,
    ]
    filterset_fields = [
        "delivery_adress",
        "promocode",
        "created_at",
        "user",
        "products",
    ]
    ordering_fields = [
        "promocode",
        "created_at",
        "user",
    ]

    @action(
        detail=False,
        methods=["post"],
        parser_classes=[MultiPartParser, FormParser]
    )
    def upload_csv(self, request):
        if 'file' not in request.FILES:
            return Response({'error': 'No file provided'}, status=400)

        orders_data = save_csv_orders(
            request.FILES["file"].file,
            encoding=request.encoding or 'utf-8'
        )

        return Response({
            'status': 'success',
            'imported': len(orders_data),
            'orders': orders_data[:10]
        })


class ShopIndexView(View):

    # @method_decorator(cache_page(60))
    def get(self, request: HttpRequest) -> HttpResponse:
        pages = [
            {"name": "Главная", "url": reverse("shopapp:index")},
            {"name": "Группы товаров", "url": reverse("shopapp:groups_list")},
            {"name": "Продукты", "url": reverse("shopapp:products_list")},
            {"name": "Заказы", "url": reverse("shopapp:orders_list")},
        ]
        context = {
            "pages": pages,
            "items": 1,
            "time_running": default_timer()
        }
        log.debug("Main page")
        log.info("Randering shop index")
        print("Shop index context", context)
        return render(request, 'shopapp/shop-index.html', context=context)


class GroupsListView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        context = {
            "form": GroupForm(),
            "groups": Group.objects.prefetch_related('permissions').all(),
        }
        return render(request, 'shopapp/groups-list.html', context=context)

    def post(self, request: HttpRequest):
        form = GroupForm(request.POST)
        if form.is_valid():
            form.save()

        return redirect(request.path)


class ProductDetailView(DetailView):
    template_name = "shopapp/product-details.html"
    # model = Product
    queryset = Product.objects.prefetch_related("images")
    context_object_name = "product"


class ProductsListView(ListView):
    template_name = 'shopapp/products-list.html'
    # model = Product
    context_object_name = "products"
    queryset = Product.objects.filter(archived=False)


class ProductCreateView(UserPassesTestMixin, CreateView):
    def test_func(self):
        # return self.request.user.groups.filter(name="secret-group").exists()
        return self.request.user.is_superuser

    model = Product
    form_class = ProductForm
    # fields = ["name", "price", "description", "discount",]
    success_url = reverse_lazy("shopapp:products_list")


class ProductCreateView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    CreateView
):
    model = Product
    form_class = ProductForm
    permission_required = "shopapp.add_product"
    template_name = 'shopapp/product_form.html'
    success_url = reverse_lazy("shopapp:products_list")

    # def test_func(self):
    #     # return self.request.user.groups.filter(name="secret-group").exists()
    #     return self.request.user.is_superuser

    def get_form_kwargs(self):
        """Передаем request.FILES в форму для создания!"""
        kwargs = super().get_form_kwargs()
        kwargs['files'] = self.request.FILES
        return kwargs

    def form_valid(self, form):
        form.instance.created_by = self.request.user

        # Сохраняем продукт + изображения
        response = super().form_valid(form)

        images = self.request.FILES.getlist('images')
        for image in images:
            ProductImage.objects.create(
                product=self.object,
                image=image,
            )

        return response


class ProductUpdateView(
    LoginRequiredMixin,
    UserPassesTestMixin,
    UpdateView
):
    model = Product
    form_class = ProductForm
    template_name_suffix = "_update_form"

    def test_func(self):
        product = self.get_object()
        user = self.request.user
        if user.is_superuser:
            return True
        return (
                user.has_perm('shopapp.change_product') and
                product.created_by == user
        )

    def get_success_url(self):
        return reverse("shopapp:product_details", kwargs={"pk": self.object.pk})


    def form_valid(self, form):
        """Сохраняем продукт + новые изображения"""
        response = super().form_valid(form)

        images = self.request.FILES.getlist('images')
        for image in images:
            ProductImage.objects.create(
                product=self.object,
                image=image,
            )
        return response


class ProductDeleteView(DeleteView):
    model = Product
    success_url = reverse_lazy("shopapp:products_list")

    def form_valid(self, form):
        success_url = self.get_success_url()
        self.object.archived = True
        self.object.save()
        return HttpResponseRedirect(success_url)


class ProductsDataExportView(View):
    def get(self, request: HttpRequest) -> JsonResponse:
        cache_key = "products_data_export"
        products_data = cache.get(cache_key)
        if products_data is None:
            products = Product.objects.order_by("pk").all()
            products_data = [
                {
                    "pk": product.pk,
                    "name": product.name,
                    "price": product.price,
                    "archived": product.archived,
                }
                for product in products
            ]
            cache.set(cache_key, products_data, 60)
        # elem = products_data[0]
        # name = elem["name"]
        # print("name:", name)
        return JsonResponse({"products": products_data})


class LatestProductsFeed(Feed):
    title = "Shop products (latest)"
    description = "Updates on changes and additions to latest products"
    link = reverse_lazy("shopapp:products_list")

    def items(self):
        return (
            Product.objects
            .filter(created_at__isnull=False)
            .order_by("-created_at")[:5]
        )

    def item_title(self, item: Product):
        return item.name

    def item_description(self, item: Product):
        return item.description[:200]



class OrderDetailView(PermissionRequiredMixin, DetailView):
    permission_required = ["shopapp.view_order"]
    queryset = (
        Order.objects
        .select_related("user")
        .prefetch_related("products")
    )

class OrdersListView(LoginRequiredMixin, ListView):
    queryset = (
        Order.objects
        .select_related("user")
        .prefetch_related("products")
    )


class OrderCreateView(CreateView):
    model = Order
    form_class = OrderForm
    success_url = reverse_lazy("shopapp:orders_list")


class OrderUpdateView(UpdateView):
    model = Order
    form_class = OrderForm
    template_name_suffix = "_update_form"

    def get_success_url(self):
        return reverse(
            "shopapp:order_details",
            kwargs={"pk": self.object.pk},
        )


class OrderDeleteView(DeleteView):
    model = Order
    success_url = reverse_lazy("shopapp:orders_list")


@method_decorator(user_passes_test(lambda u: u.is_staff), name='dispatch')
class OrdersDataExportView(View):
    def get(self, request: HttpRequest) -> JsonResponse:
        orders = Order.objects.order_by("pk").all()
        orders_data = [
            {
                "pk": order.pk,
                "delivery_adress": order.delivery_adress,
                "promocode": order.promocode,
                "user": order.user.pk,
                "products": [p.pk for p in order.products.all()],
            }
            for order in orders
        ]
        return JsonResponse({"orders":orders_data})


class UserOrdersListView(LoginRequiredMixin, ListView):
    template_name = 'shopapp/user_orders.html'
    context_object_name = 'orders'
    paginate_by = 10

    def get(self, request, *args, **kwargs):
        self.owner = get_object_or_404(User, id=self.kwargs['user_id'])
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        # Фильтруем заказы по self.owner
        return Order.objects.filter(user=self.owner).select_related('user').prefetch_related('products')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Добавляем информацию о пользователе
        context['owner'] = self.owner
        context['total_orders'] = self.owner.order_set.count()
        return context


class UserOrdersExportView(View):
    http_method_names = ['get']

    def get(self, request, user_id):

        cache_key = f"user_orders_export_{user_id}"


        cached_data = cache.get(cache_key)
        if cached_data is not None:
            return JsonResponse(cached_data, safe=False)


        owner = get_object_or_404(User, id=user_id)
        orders = Order.objects.filter(user=owner).order_by('id')


        orders_data = serializers.serialize('json', orders)


        response_data = {'orders': orders_data}


        cache.set(cache_key, response_data, 300)

        return JsonResponse(response_data, safe=False)

