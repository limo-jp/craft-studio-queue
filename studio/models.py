from django.db import models
from decimal import Decimal
from django.conf import settings
from django.db.models import Sum

# Create your models here.
class StudioProfile(models.Model):
    ROLE_CHOICES = [
        ("maker", "Lead Maker / Manager"),
        ("assistant", "Craft Assistant"),
        ("viewer", "Read-Only Viewer"),
    ]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="assistant")

    def _str_(self):
        return f"{self.user.username} ({self.get_role_display()})"


class CraftOrder(models.Model):
    STATUS_CHOICES = [
        ("quote_sent", "Quote Sent / Pending Deposit"),
        ("sourcing", "Sourcing Yarn & Supplies"),
        ("crafting", "Crafting in Progress"),
        ("finishing", "Finishing & Packaging"),
        ("ready_pickup", "Ready for Pickup / Delivery"),
        ("delivered", "Delivered & Settled"),
        ("cancelled", "Cancelled"),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="craft_orders"
    )
    client_name = models.CharField(max_length=120)
    client_contact = models.CharField(max_length=120, blank=True)
    item_title = models.CharField(max_length=150)
    custom_specs = models.TextField(help_text="Colors, dimensions, yarn/ribbon specs, notes")
    due_date = models.DateField()
    quoted_price = models.DecimalField(max_digits=10, decimal_places=2)
    deposit_paid = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="inquiry")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["due_date", "-created_at"]

    def _str_(self):
        return f"{self.item_title} — {self.client_name}"

    @property
    def material_total(self):
        agg = self.materials.aggregate(total=Sum("cost"))["total"]
        return agg if agg is not None else Decimal("0.00")

    @property
    def balance_due(self):
        return max(Decimal("0.00"), self.quoted_price - self.deposit_paid)

    @property
    def estimated_profit(self):
        return self.quoted_price - self.material_total


class MaterialCost(models.Model):
    order = models.ForeignKey(
        CraftOrder, on_delete=models.CASCADE, related_name="materials"
    )
    material_name = models.CharField(max_length=120)
    quantity = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("1.00"))
    cost = models.DecimalField(max_digits=10, decimal_places=2)

    def _str_(self):
        return f"{self.material_name} ({self.cost})"