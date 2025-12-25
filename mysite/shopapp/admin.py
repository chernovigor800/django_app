from django.contrib import admin
from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render, redirect
from django.urls import path
from django.utils.translation import ngettext
from django.db import connection

from .common import save_csv_products, save_csv_orders
from .models import Product, Order, ProductImage
from .admin_mixins import ExportAsCSVMixin
from .forms import CSVImportForm


class OrderInline(admin.TabularInline):
    model = Product.orders.through


class ProductInLine(admin.StackedInline):
    model = ProductImage


@admin.action(description="Archive products")
def mark_archived(modeladmin: admin.ModelAdmin, request: HttpRequest, queryset: QuerySet):
    queryset.update(archived=True)


@admin.action(description="Unarchive products")
def mark_unarchived(modeladmin: admin.ModelAdmin, request: HttpRequest, queryset: QuerySet):
    queryset.update(archived=False)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin, ExportAsCSVMixin):
    actions = [
        mark_archived,
        mark_unarchived,
        "export_csv",
    ]
    inlines = [
        OrderInline,
        ProductInLine,
    ]
    list_display = ('pk', 'name', 'description_short', 'price', 'discount', 'archived', 'products_count')
    list_display_links = ('pk', 'name')
    ordering = ('-name', 'pk')
    search_fields = ('name', 'description', 'price')
    fieldsets = [
        (None, {
            "fields": ("name", "description"),
        }),
        ("Price options", {
            "fields": ("price", "discount"),
            "classes": ("wide", "collapse"),
        }),
        ("Images", {
            "fields": ("preview",),
        }),
        ("Extra options", {
            "fields": ("archived",),
            "classes": ("collapse",),
            "description": "Extra options. Field 'archived' is for soft delete",
        })
    ]

    def description_short(self, obj):
        if len(obj.description) < 48:
            return obj.description
        return obj.description[:48] + "..."

    description_short.short_description = 'Description'

    def products_count(self, obj):
        total = Product.objects.count()
        return ngettext('{count} product', '{count} products', total).format(count=total)

    products_count.short_description = 'Total products'

    change_list_template = "shopapp/products_changelist.html"

    def import_csv(self, request: HttpRequest) -> HttpResponse:
        if request.method == "GET":
            form = CSVImportForm()
            return render(request, "admin/csv_form.html", {"form": form})

        form = CSVImportForm(request.POST, request.FILES)
        if not form.is_valid():
            return render(request, "admin/csv_form.html", {"form": form}, status=400)


        products_data = save_csv_products(
            file=form.files["csv_file"].file,
            encoding=request.encoding or 'utf-8'
        )

        self.message_user(request, f"Imported {len(products_data)} products from CSV!")
        return redirect("..")

    def get_urls(self):
        urls = super().get_urls()
        new_urls = [
            path(
                "import-products-csv/",
                self.import_csv,
                name="import_products_csv",
            ),
        ]
        return new_urls + urls


# admin.site.register(Product, ProductAdmin)


# class ProductInline(admin.TabularInline):
class ProductInline(admin.StackedInline):
    model = Order.products.through


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    inlines = [ProductInline]
    list_display = ('delivery_adress', 'promocode', 'created_at', 'user_verbose', 'products_count', 'products_ids')
    list_filter = ('created_at', 'promocode')
    search_fields = ('delivery_adress', 'promocode', 'user__username')
    ordering = ('-created_at',)

    def get_queryset(self, request):
        return Order.objects.select_related('user')

    def user_verbose(self, obj):
        """Имя или username пользователя"""
        return obj.user.first_name or obj.user.username or 'Anonymous'

    user_verbose.short_description = 'User'

    def products_count(self, obj):
        """Количество продуктов"""
        if not obj.pk:
            return 0
        return obj.products.count()

    products_count.short_description = 'Count'

    @admin.display(description='Products (ID)')
    def products_ids(self, obj):
        """Только ID через through таблицу - НИКОГДА Product.None!"""
        if not obj.pk:
            return "—"

        OrderProduct = Order.products.through
        product_ids = list(
            OrderProduct.objects
            .filter(order_id=obj.pk)
            .values_list('product_id', flat=True)[:10]
        )
        return ", ".join(map(str, product_ids)) if product_ids else "No products"

    change_list_template = "shopapp/orders_changelist.html"

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['total_orders'] = Order.objects.count()
        return super().changelist_view(request, extra_context=extra_context)

    def import_csv(self, request: HttpRequest) -> HttpResponse:
        if request.method == "GET":
            form = CSVImportForm()
            return render(request, "admin/csv_form.html", {"form": form})

        form = CSVImportForm(request.POST, request.FILES)
        if not form.is_valid():
            return render(request, "admin/csv_form.html", {"form": form}, status=400)

        try:
            orders_data = save_csv_orders(
                file=form.files["csv_file"].file,
                encoding=request.encoding or 'utf-8'
            )
            self.message_user(request, f"✅ Imported {len(orders_data)} orders from CSV!")
        except Exception as e:
            self.message_user(request, f"❌ Error: {str(e)}", level='ERROR')

        return redirect("..")

    def get_urls(self):
        urls = super().get_urls()
        new_urls = [
            path("import-orders-csv/", self.import_csv, name="import_orders_csv"),
        ]
        return new_urls + urls

