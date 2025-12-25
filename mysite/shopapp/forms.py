from django import forms
from django.forms import ModelForm, ClearableFileInput
from django.contrib.auth.models import Group

from .models import Product, Order


class GroupForm(ModelForm):

    class Meta:
        model = Group
        fields = ["name"]


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultiFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={'multiple': True}))
        kwargs.setdefault("required", False)
        super().__init__(*args, **kwargs)

    def to_python(self, data):
        if not data:
            return []
        return data


class ProductForm(ModelForm):
    images = MultiFileField()  # ✅ Multiple upload в форме!

    class Meta:
        model = Product
        fields = ['name', 'price', 'description', 'discount', 'preview']
        widgets = {
            'name': forms.TextInput(attrs={'maxlength': '50'}),
            'price': forms.NumberInput(attrs={
                'min': '0',
                'max': '10000',
                'step': '0.01',
                }
            ),
            'description': forms.Textarea(attrs={'rows': 4}),
            'discount': forms.NumberInput(attrs={
                'min': '0',
                'max': '100',
                'step': '1',
                }
            ),
        }
        labels = {
            'name': 'Product name',
            'price': 'Price',
            'description': 'Description',
            'discount': 'Discount',
        }




class OrderForm(ModelForm):
    products = forms.ModelMultipleChoiceField(
        queryset=Product.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False
    )

    class Meta:
        model = Order
        fields = ['user', 'delivery_adress', 'promocode', 'products']
        widgets = {
            'user': forms.Select(attrs={'class': 'form-control'}),
            'delivery_adress': forms.Textarea(attrs={'rows': 4}),
            'promocode': forms.TextInput(attrs={'placeholder': 'Введите промокод'}),
        }
        labels = {
            'user': 'User',
            'delivery_adress': 'Delivery address',
            'promocode': 'Promocode',
            'products': 'Products',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['products'].queryset = Product.objects.filter(archived=False)


class CSVImportForm(forms.Form):
    csv_file = forms.FileField()

