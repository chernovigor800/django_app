from django.contrib.auth.models import User
from django.core.management import BaseCommand
# from django.db import transaction
from shopapp.models import Order, Product


# class Command(BaseCommand):
#     # @transaction.atomic
#     def handle(self, *args, **options):
#         self.stdout.write("Start DEMO select fields")
#         products_values = Product.objects.values("pk", "name")
#         for p_values in products_values:
#             print(p_values)
#         self.stdout.write(f"Done")


class Command(BaseCommand):
    # @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write("Start DEMO select fields")
        users_info = User.objects.values_list("username", flat=True)
        print(list(users_info))
        for user_info in users_info:
            print(user_info)
        self.stdout.write(f"Done")