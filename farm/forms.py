from decimal import Decimal

from django import forms

from .models import (
    Animal,
    AnimalHealthRecord,
    CropRecord,
    FarmingSchedule,
    Vegetable,
    Product,
    Customer,
    Sale,
    Expense,
    AIDetectionHistory,
    Disease,
)


class AnimalForm(forms.ModelForm):
    class Meta:
        model = Animal
        fields = (
            "species",
            "name_or_tag",
            "breed",
            "gender",
            "age_months",
            "quantity",
            "status",
            "feeding_notes",
        )


class AnimalHealthRecordForm(forms.ModelForm):
    class Meta:
        model = AnimalHealthRecord
        fields = (
            "record_type",
            "description",
            "record_date",
            "next_due_date",
            "outcome",
        )
        widgets = {
            "record_date": forms.DateInput(attrs={"type": "date"}),
            "next_due_date": forms.DateInput(attrs={"type": "date"}),
        }


class VegetableForm(forms.ModelForm):
    class Meta:
        model = Vegetable
        fields = ("category", "name", "plot_name", "area_sqm")
        labels = {"name": "Vegetable type"}


class CropRecordForm(forms.ModelForm):
    class Meta:
        model = CropRecord
        fields = (
            "vegetable",
            "planting_date",
            "expected_harvest_date",
            "actual_harvest_date",
            "growth_stage",
            "quantity_planted",
            "quantity_harvested",
            "health_status",
            "notes",
        )
        widgets = {
            "planting_date": forms.DateInput(attrs={"type": "date"}),
            "expected_harvest_date": forms.DateInput(attrs={"type": "date"}),
            "actual_harvest_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        if owner is not None:
            self.fields["vegetable"].queryset = Vegetable.objects.filter(owner=owner)


class FarmingScheduleForm(forms.ModelForm):
    class Meta:
        model = FarmingSchedule
        fields = (
            "activity_type",
            "title",
            "animal",
            "crop",
            "due_datetime",
            "recurrence",
            "status",
        )
        widgets = {
            "due_datetime": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
        }

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        if owner is not None:
            self.fields["animal"].queryset = Animal.objects.filter(owner=owner)
            self.fields["crop"].queryset = CropRecord.objects.filter(
                vegetable__owner=owner
            )


class ProductForm(forms.ModelForm):
    category = forms.ChoiceField(
        choices=(
            ("Vegetables", "Vegetables"),
            ("Fruits", "Fruits"),
            ("Meals", "Meals"),
        ),
    )

    class Meta:
        model = Product
        fields = ("name", "category", "unit", "unit_price", "stock_quantity")
        help_texts = {
            "category": (
                "Choose the category shown in the public shop."
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if (
            self.instance
            and self.instance.pk
            and self.instance.category
            not in ("Vegetables", "Fruits", "Meals")
        ):
            self.fields["category"].choices = (
                ("Vegetables", "Vegetables"),
                ("Fruits", "Fruits"),
                ("Meals", "Meals"),
                (self.instance.category, self.instance.category),
            )


class StorefrontCheckoutForm(forms.Form):
    name = forms.CharField(max_length=100)
    phone = forms.CharField(max_length=20)
    address = forms.CharField(max_length=255)


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ("name", "phone", "address")


class StoreCartItemForm(forms.Form):
    quantity = forms.DecimalField(
        min_value=Decimal("0.01"),
        max_digits=12,
        decimal_places=2,
    )


class SaleForm(forms.ModelForm):
    class Meta:
        model = Sale
        fields = ("customer", "sale_date", "payment_status")
        widgets = {
            "sale_date": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
        }

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        if owner is not None:
            self.fields["customer"].queryset = Customer.objects.filter(owner=owner)


class SaleItemForm(forms.Form):
    product = forms.ModelChoiceField(queryset=Product.objects.none())
    quantity = forms.DecimalField(
        min_value=0.01,
        max_digits=12,
        decimal_places=2,
    )

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        if owner is not None:
            self.fields["product"].queryset = Product.objects.filter(owner=owner)


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ("description", "amount", "expense_date")
        widgets = {
            "expense_date": forms.DateInput(attrs={"type": "date"}),
        }


class DiseaseDetectionForm(forms.Form):
    target_type = forms.ChoiceField(
        choices=(
            ("animal", "Animal"),
            ("vegetable", "Vegetable"),
        )
    )
    animal = forms.ModelChoiceField(
        queryset=Animal.objects.none(),
        required=False,
    )
    crop = forms.ModelChoiceField(
        queryset=CropRecord.objects.none(),
        required=False,
    )
    image = forms.ImageField()

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        if owner is not None:
            self.fields["animal"].queryset = Animal.objects.filter(owner=owner)
            self.fields["crop"].queryset = CropRecord.objects.filter(
                vegetable__owner=owner
            )
