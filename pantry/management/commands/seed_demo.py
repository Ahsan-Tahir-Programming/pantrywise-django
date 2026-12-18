from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from pantry.models import ItemActivity, PantryItem


class Command(BaseCommand):
    help = "Add sample pantry items and activity for an existing user."

    def add_arguments(self, parser):
        parser.add_argument(
            "--username",
            required=True,
            help="Username of the account that should receive the sample data.",
        )

    def handle(self, *args, **options):
        try:
            owner = get_user_model().objects.get(username=options["username"])
        except get_user_model().DoesNotExist as exc:
            raise CommandError(
                f"No account exists with username {options['username']!r}. "
                "Create an account first."
            ) from exc

        today = timezone.localdate()
        samples = [
            ("Baby spinach", PantryItem.Category.PRODUCE, "1", PantryItem.Unit.PACK, 1, "Fridge"),
            ("Strawberries", PantryItem.Category.PRODUCE, "250", PantryItem.Unit.GRAM, 2, "Fridge"),
            ("Oat milk", PantryItem.Category.DAIRY, "1", PantryItem.Unit.LITRE, 3, "Fridge"),
            ("Sourdough bread", PantryItem.Category.BAKERY, "1", PantryItem.Unit.ITEM, 4, "Bread box"),
            ("Free-range eggs", PantryItem.Category.DAIRY, "6", PantryItem.Unit.ITEM, 8, "Fridge"),
            ("Tinned tomatoes", PantryItem.Category.PANTRY, "2", PantryItem.Unit.PACK, None, "Cupboard"),
            ("Rolled oats", PantryItem.Category.PANTRY, "500", PantryItem.Unit.GRAM, None, "Cupboard"),
            ("Frozen peas", PantryItem.Category.FROZEN, "1", PantryItem.Unit.PACK, 10, "Freezer"),
            ("Greek yogurt", PantryItem.Category.DAIRY, "2", PantryItem.Unit.PACK, -1, "Fridge"),
            ("Parmesan", PantryItem.Category.DAIRY, "150", PantryItem.Unit.GRAM, 12, "Fridge"),
            ("Fresh basil", PantryItem.Category.PRODUCE, "1", PantryItem.Unit.ITEM, 0, "Fridge"),
            ("Soft avocados", PantryItem.Category.PRODUCE, "2", PantryItem.Unit.ITEM, -2, "Fruit bowl"),
        ]
        activity_by_name = {
            "Fresh basil": ItemActivity.Action.USED,
            "Soft avocados": ItemActivity.Action.DISCARDED,
        }
        added = 0

        for name, category, quantity, unit, expiry_offset, location in samples:
            status = activity_by_name.get(name, PantryItem.Status.IN_STOCK)
            expiry_date = (
                today + timedelta(days=expiry_offset)
                if expiry_offset is not None
                else None
            )
            item, created = PantryItem.objects.get_or_create(
                owner=owner,
                name=name,
                defaults={
                    "category": category,
                    "quantity": Decimal(quantity),
                    "unit": unit,
                    "location": location,
                    "expiry_date": expiry_date,
                    "status": status,
                },
            )
            added += created
            action = activity_by_name.get(name)
            if action is not None:
                ItemActivity.objects.get_or_create(
                    owner=owner,
                    item=item,
                    action=action,
                    defaults={"quantity": item.quantity},
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data ready for {owner.username}: "
                f"{added} item(s) added; existing items were left unchanged."
            )
        )
