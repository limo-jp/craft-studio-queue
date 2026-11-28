from django import forms
from .models import CraftOrder, MaterialCost


class CraftOrderForm(forms.ModelForm):
    class Meta:
        model = CraftOrder
        fields = [
            "client_name",
            "client_contact",
            "item_title",
            "custom_specs",
            "due_date",
            "quoted_price",
            "deposit_paid",
            "status",
        ]
        widgets = {
            "due_date": forms.DateInput(attrs={"type": "date"}),
            "custom_specs": forms.Textarea(attrs={"rows": 3}),
        }


class MaterialCostForm(forms.ModelForm):
    class Meta:
        model = MaterialCost
        fields = ["material_name", "quantity", "cost"]