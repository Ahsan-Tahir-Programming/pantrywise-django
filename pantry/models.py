from datetime import timedelta

from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


def format_quantity(quantity, unit):
    unit_label = unit
    if unit in {
        PantryItem.Unit.ITEM,
        PantryItem.Unit.PACK,
        PantryItem.Unit.JAR,
    } and quantity != 1:
        unit_label = f"{unit_label}s"
    return f"{format(quantity.normalize(), 'f')} {unit_label}"


class PantryItem(models.Model):
    class Category(models.TextChoices):
        PRODUCE = "produce", "Produce"
        DAIRY = "dairy", "Dairy"
        MEAT = "meat", "Meat & seafood"
        BAKERY = "bakery", "Bakery"
        PANTRY = "pantry", "Pantry"
        FROZEN = "frozen", "Frozen"
        OTHER = "other", "Other"

    class Unit(models.TextChoices):
        ITEM = "item", "item"
        GRAM = "g", "g"
        KILOGRAM = "kg", "kg"
        MILLILITRE = "ml", "ml"
        LITRE = "l", "L"
        PACK = "pack", "pack"
        JAR = "jar", "jar"

    class Status(models.TextChoices):
        IN_STOCK = "in_stock", "In stock"
        USED = "used", "Used"
        DISCARDED = "discarded", "Discarded"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="pantry_items",
    )
    name = models.CharField(max_length=100)
    category = models.CharField(
        max_length=16,
        choices=Category.choices,
        default=Category.OTHER,
    )
    quantity = models.DecimalField(max_digits=8, decimal_places=2)
    unit = models.CharField(max_length=8, choices=Unit.choices, default=Unit.ITEM)
    location = models.CharField(max_length=60, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    notes = models.CharField(max_length=300, blank=True)
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.IN_STOCK,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = [F("expiry_date").asc(nulls_last=True), "name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="pantry_item_quantity_positive",
            ),
        ]
        indexes = [
            models.Index(fields=["owner", "status", "expiry_date"]),
            models.Index(fields=["owner", "category"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.quantity_display})"

    @property
    def quantity_display(self):
        return format_quantity(self.quantity, self.unit)

    @property
    def days_until_expiry(self):
        if self.expiry_date is None:
            return None
        return (self.expiry_date - timezone.localdate()).days

    @property
    def expiry_label(self):
        days = self.days_until_expiry
        if days is None:
            return "No expiry date"
        if days < 0:
            return f"Expired {abs(days)} day{'s' if days != -1 else ''} ago"
        if days == 0:
            return "Expires today"
        if days == 1:
            return "Expires tomorrow"
        return f"Expires in {days} days"

    @property
    def expiry_state(self):
        days = self.days_until_expiry
        if days is None:
            return "none"
        if days < 0:
            return "expired"
        if days <= 3:
            return "urgent"
        return "fresh"


class ItemActivity(models.Model):
    class Action(models.TextChoices):
        USED = "used", "Used"
        DISCARDED = "discarded", "Discarded"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="pantry_activity",
    )
    item = models.ForeignKey(
        PantryItem,
        on_delete=models.CASCADE,
        related_name="activity",
    )
    action = models.CharField(max_length=10, choices=Action.choices)
    quantity = models.DecimalField(max_digits=8, decimal_places=2)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["owner", "created_at"])]

    def __str__(self):
        return f"{self.get_action_display()}: {self.item.name}"

    @property
    def quantity_display(self):
        return format_quantity(self.quantity, self.item.unit)

    @classmethod
    def recent_for(cls, owner, days=30):
        since = timezone.now() - timedelta(days=days)
        return cls.objects.filter(owner=owner, created_at__gte=since)
