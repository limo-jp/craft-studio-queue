from django.shortcuts import render
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.core.exceptions import PermissionDenied
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from .forms import CraftOrderForm, MaterialCostForm
from .models import CraftOrder, MaterialCost, StudioProfile
from .services import convert_amount, get_exchange_rate


def _user_role(user):
    if user.is_superuser or user.is_staff:
        return "maker"
    profile = StudioProfile.objects.filter(user=user).first()
    return profile.role if profile else "assistant"


def _can_edit(user, order):
    role = _user_role(user)
    if role == "viewer":
        return False
    if role == "maker":
        return True
    return order.owner == user


def _can_delete(user, order):
    role = _user_role(user)
    return role == "maker" or order.owner == user


def signup(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            StudioProfile.objects.create(user=user, role="assistant")
            login(request, user)
            return redirect("dashboard")
    else:
        form = UserCreationForm()
    return render(request, "registration/signup.html", {"form": form})


@login_required
def dashboard(request):
    status_filter = request.GET.get("status", "")
    currency = request.GET.get("currency", "KES").upper()

    orders = CraftOrder.objects.all()
    if status_filter:
        orders = orders.filter(status=status_filter)

    total_quoted = orders.aggregate(s=Sum("quoted_price"))["s"] or Decimal("0.00")
    total_deposits = orders.aggregate(s=Sum("deposit_paid"))["s"] or Decimal("0.00")
    total_materials = (
        MaterialCost.objects.filter(order__in=orders).aggregate(s=Sum("cost"))["s"]
        or Decimal("0.00")
    )
    open_orders_count = orders.exclude(status__in=["delivered", "cancelled"]).count()

    rate, is_live = get_exchange_rate(target_currency=currency, base_currency="KES")
    converted_revenue = convert_amount(total_quoted, rate)

    context = {
        "orders": orders,
        "status_filter": status_filter,
        "status_choices": CraftOrder.STATUS_CHOICES,
        "total_quoted": total_quoted,
        "total_deposits": total_deposits,
        "total_materials": total_materials,
        "net_margin": total_quoted - total_materials,
        "open_orders_count": open_orders_count,
        "currency": currency,
        "rate": rate,
        "is_live_rate": is_live,
        "converted_revenue": converted_revenue,
    }
    return render(request, "studio/dashboard.html", context)


@login_required
def order_detail(request, pk):
    order = get_object_or_404(CraftOrder, pk=pk)
    if request.method == "POST":
        if not _can_edit(request.user, order):
            raise PermissionDenied("You do not have permission to add materials.")
        mat_form = MaterialCostForm(request.POST)
        if mat_form.is_valid():
            material = mat_form.save(commit=False)
            material.order = order
            material.save()
            return redirect("order_detail", pk=order.pk)
    else:
        mat_form = MaterialCostForm()

    return render(
        request,
        "studio/order_detail.html",
        {
            "order": order,
            "materials": order.materials.all(),
            "mat_form": mat_form,
            "can_edit": _can_edit(request.user, order),
            "can_delete": _can_delete(request.user, order),
        },
    )


@login_required
def order_create(request):
    if _user_role(request.user) == "viewer":
        raise PermissionDenied("Viewers cannot create orders.")

    if request.method == "POST":
        form = CraftOrderForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.owner = request.user
            order.save()
            return redirect("order_detail", pk=order.pk)
    else:
        form = CraftOrderForm()
    return render(request, "studio/order_form.html", {"form": form, "action": "Create"})


@login_required
def order_update(request, pk):
    order = get_object_or_404(CraftOrder, pk=pk)
    if not _can_edit(request.user, order):
        raise PermissionDenied("You do not have permission to edit this order.")

    if request.method == "POST":
        form = CraftOrderForm(request.POST, instance=order)
        if form.is_valid():
            form.save()
            return redirect("order_detail", pk=order.pk)
    else:
        form = CraftOrderForm(instance=order)
    return render(
        request, "studio/order_form.html", {"form": form, "action": "Update", "order": order}
    )


@login_required
def order_delete(request, pk):
    order = get_object_or_404(CraftOrder, pk=pk)
    if not _can_delete(request.user, order):
        raise PermissionDenied("You do not have permission to delete this order.")

    if request.method == "POST":
        order.delete()
        return redirect("dashboard")
    return render(request, "studio/order_confirm_delete.html", {"order": order})