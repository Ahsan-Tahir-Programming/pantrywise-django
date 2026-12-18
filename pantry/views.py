from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from .forms import PantryItemForm, SignUpForm
from .models import ItemActivity, PantryItem


@login_required
def dashboard(request):
    today = timezone.localdate()
    in_stock = PantryItem.objects.filter(
        owner=request.user,
        status=PantryItem.Status.IN_STOCK,
    )
    recent_activity = ItemActivity.recent_for(request.user).select_related("item")
    recent_counts = recent_activity.aggregate(
        used=Count("id", filter=Q(action=ItemActivity.Action.USED)),
        discarded=Count("id", filter=Q(action=ItemActivity.Action.DISCARDED)),
    )

    context = {
        "in_stock_count": in_stock.count(),
        "expiring_count": in_stock.filter(
            expiry_date__gte=today,
            expiry_date__lte=today + timedelta(days=3),
        ).count(),
        "expired_count": in_stock.filter(expiry_date__lt=today).count(),
        "used_count": recent_counts["used"],
        "discarded_count": recent_counts["discarded"],
        "priority_items": in_stock.filter(expiry_date__lte=today + timedelta(days=3))
        .exclude(expiry_date__isnull=True)[:5],
        "recent_activity": recent_activity[:6],
    }
    return render(request, "pantry/dashboard.html", context)


@login_required
def item_list(request):
    items = PantryItem.objects.filter(owner=request.user)
    search = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    status = request.GET.get("status", "")

    if search:
        items = items.filter(Q(name__icontains=search) | Q(notes__icontains=search))
    if category in PantryItem.Category.values:
        items = items.filter(category=category)
    else:
        category = ""
    if status in PantryItem.Status.values:
        items = items.filter(status=status)
    else:
        status = ""

    page_obj = Paginator(items, 12).get_page(request.GET.get("page"))
    return render(
        request,
        "pantry/item_list.html",
        {
            "items": page_obj,
            "page_obj": page_obj,
            "search": search,
            "selected_category": category,
            "selected_status": status,
            "categories": PantryItem.Category.choices,
            "statuses": PantryItem.Status.choices,
            "result_count": page_obj.paginator.count,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def item_create(request):
    form = PantryItemForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.owner = request.user
        item.save()
        messages.success(request, f"{item.name} was added to your pantry.")
        return redirect("pantry:item_list")
    return render(
        request,
        "pantry/item_form.html",
        {"form": form, "page_title": "Add pantry item", "submit_label": "Add item"},
    )


@login_required
@require_http_methods(["GET", "POST"])
def item_update(request, pk):
    item = get_object_or_404(
        PantryItem,
        pk=pk,
        owner=request.user,
        status=PantryItem.Status.IN_STOCK,
    )
    form = PantryItemForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"{item.name} was updated.")
        return redirect("pantry:item_list")
    return render(
        request,
        "pantry/item_form.html",
        {
            "form": form,
            "item": item,
            "page_title": "Edit pantry item",
            "submit_label": "Save changes",
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def item_delete(request, pk):
    item = get_object_or_404(
        PantryItem,
        pk=pk,
        owner=request.user,
        status=PantryItem.Status.IN_STOCK,
    )
    if request.method == "POST":
        name = item.name
        item.delete()
        messages.success(request, f"{name} was removed from your pantry.")
        return redirect("pantry:item_list")
    return render(request, "pantry/item_confirm_delete.html", {"item": item})


@login_required
@require_POST
def mark_item(request, pk, action):
    status_by_action = {
        ItemActivity.Action.USED: PantryItem.Status.USED,
        ItemActivity.Action.DISCARDED: PantryItem.Status.DISCARDED,
    }
    if action not in status_by_action:
        raise Http404

    with transaction.atomic():
        item = get_object_or_404(
            PantryItem.objects.select_for_update(),
            pk=pk,
            owner=request.user,
        )
        if item.status != PantryItem.Status.IN_STOCK:
            messages.warning(
                request,
                f"{item.name} has already been moved out of your pantry.",
            )
            return redirect("pantry:item_list")

        item.status = status_by_action[action]
        item.save(update_fields=["status", "updated_at"])
        ItemActivity.objects.create(
            owner=request.user,
            item=item,
            action=action,
            quantity=item.quantity,
        )

    if action == ItemActivity.Action.USED:
        messages.success(request, f"Nice work — {item.name} was logged as used.")
    else:
        messages.info(request, f"{item.name} was logged as discarded.")
    return redirect("pantry:item_list")


def signup(request):
    if request.user.is_authenticated:
        return redirect("pantry:dashboard")

    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Welcome to PantryWise. Let's stock your pantry.")
        return redirect("pantry:dashboard")
    return render(request, "pantry/registration/signup.html", {"form": form})
