from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import ItemActivity, PantryItem


class PantryWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.owner = user_model.objects.create_user(
            username="sam",
            email="sam@example.com",
            password="A-sensible-demo-password-42!",
        )
        cls.other_user = user_model.objects.create_user(
            username="other",
            password="Another-sensible-password-42!",
        )
        cls.expiring_item = PantryItem.objects.create(
            owner=cls.owner,
            name="Baby spinach",
            category=PantryItem.Category.PRODUCE,
            quantity=Decimal("1.00"),
            unit=PantryItem.Unit.PACK,
            expiry_date=timezone.localdate() + timedelta(days=2),
        )
        cls.no_expiry_item = PantryItem.objects.create(
            owner=cls.owner,
            name="Dried lentils",
            category=PantryItem.Category.PANTRY,
            quantity=Decimal("1.00"),
            unit=PantryItem.Unit.PACK,
        )
        cls.other_item = PantryItem.objects.create(
            owner=cls.other_user,
            name="Private oat milk",
            category=PantryItem.Category.DAIRY,
            quantity=Decimal("1.00"),
            unit=PantryItem.Unit.ITEM,
        )

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("pantry:dashboard"))

        self.assertRedirects(
            response,
            f"{reverse('pantry:login')}?next={reverse('pantry:dashboard')}",
        )

    def test_authentication_pages_render(self):
        self.assertEqual(self.client.get(reverse("pantry:login")).status_code, 200)
        self.assertEqual(self.client.get(reverse("pantry:signup")).status_code, 200)

    def test_dashboard_shows_only_the_signed_in_users_inventory(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse("pantry:dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Baby spinach")
        self.assertNotContains(response, "Private oat milk")
        self.assertEqual(response.context["in_stock_count"], 2)
        self.assertEqual(response.context["expiring_count"], 1)

    def test_quantity_display_uses_clean_precision_and_pluralization(self):
        self.assertEqual(self.expiring_item.quantity_display, "1 pack")
        self.expiring_item.quantity = Decimal("2.50")
        self.assertEqual(self.expiring_item.quantity_display, "2.5 packs")

    def test_signup_creates_an_account_and_starts_a_session(self):
        response = self.client.post(
            reverse("pantry:signup"),
            {
                "username": "new-cook",
                "email": "cook@example.com",
                "password1": "A-strong-example-password-82!",
                "password2": "A-strong-example-password-82!",
            },
        )

        self.assertRedirects(response, reverse("pantry:dashboard"))
        self.assertTrue(
            get_user_model().objects.filter(username="new-cook").exists()
        )
        new_user = get_user_model().objects.get(username="new-cook")
        self.assertEqual(int(self.client.session["_auth_user_id"]), new_user.pk)

    def test_create_item_assigns_owner_and_persists_expiry(self):
        self.client.force_login(self.owner)
        expiry_date = timezone.localdate() + timedelta(days=7)

        response = self.client.post(
            reverse("pantry:item_create"),
            {
                "name": "Brown rice",
                "category": PantryItem.Category.PANTRY,
                "quantity": "2",
                "unit": PantryItem.Unit.KILOGRAM,
                "location": "Cupboard",
                "expiry_date": expiry_date.isoformat(),
                "notes": "Opened this week",
            },
        )

        self.assertRedirects(response, reverse("pantry:item_list"))
        item = PantryItem.objects.get(name="Brown rice")
        self.assertEqual(item.owner, self.owner)
        self.assertEqual(item.expiry_date, expiry_date)

    def test_invalid_quantity_is_rejected(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("pantry:item_create"),
            {
                "name": "Apples",
                "category": PantryItem.Category.PRODUCE,
                "quantity": "0",
                "unit": PantryItem.Unit.ITEM,
                "location": "",
                "expiry_date": "",
                "notes": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(PantryItem.objects.filter(name="Apples").exists())
        self.assertFormError(
            response.context["form"],
            "quantity",
            "Quantity must be greater than zero.",
        )

    def test_marking_item_used_creates_one_activity_record(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse(
                "pantry:mark_item",
                args=[self.expiring_item.pk, ItemActivity.Action.USED],
            )
        )

        self.assertRedirects(response, reverse("pantry:item_list"))
        self.expiring_item.refresh_from_db()
        self.assertEqual(self.expiring_item.status, PantryItem.Status.USED)
        activity = ItemActivity.objects.get(item=self.expiring_item)
        self.assertEqual(activity.owner, self.owner)
        self.assertEqual(activity.quantity, self.expiring_item.quantity)

    def test_marking_item_discarded_records_the_discard(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse(
                "pantry:mark_item",
                args=[self.expiring_item.pk, ItemActivity.Action.DISCARDED],
            )
        )

        self.assertRedirects(response, reverse("pantry:item_list"))
        self.expiring_item.refresh_from_db()
        self.assertEqual(self.expiring_item.status, PantryItem.Status.DISCARDED)
        self.assertEqual(
            ItemActivity.objects.get(item=self.expiring_item).action,
            ItemActivity.Action.DISCARDED,
        )

    def test_terminal_item_cannot_be_logged_twice(self):
        self.client.force_login(self.owner)
        url = reverse(
            "pantry:mark_item",
            args=[self.expiring_item.pk, ItemActivity.Action.USED],
        )

        self.client.post(url)
        response = self.client.post(url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            ItemActivity.objects.filter(item=self.expiring_item).count(),
            1,
        )

    def test_cannot_read_or_change_another_users_item(self):
        self.client.force_login(self.owner)
        edit_response = self.client.get(
            reverse("pantry:item_update", args=[self.other_item.pk])
        )
        action_response = self.client.post(
            reverse(
                "pantry:mark_item",
                args=[self.other_item.pk, ItemActivity.Action.DISCARDED],
            )
        )

        self.assertEqual(edit_response.status_code, 404)
        self.assertEqual(action_response.status_code, 404)
        self.other_item.refresh_from_db()
        self.assertEqual(self.other_item.status, PantryItem.Status.IN_STOCK)

    def test_item_actions_reject_get_requests(self):
        self.client.force_login(self.owner)

        response = self.client.get(
            reverse(
                "pantry:mark_item",
                args=[self.expiring_item.pk, ItemActivity.Action.DISCARDED],
            )
        )

        self.assertEqual(response.status_code, 405)
        self.assertFalse(
            ItemActivity.objects.filter(item=self.expiring_item).exists()
        )

    def test_inventory_filters_by_search_and_status(self):
        self.client.force_login(self.owner)
        self.client.post(
            reverse(
                "pantry:mark_item",
                args=[self.expiring_item.pk, ItemActivity.Action.USED],
            )
        )

        response = self.client.get(
            reverse("pantry:item_list"),
            {"q": "spinach", "status": PantryItem.Status.USED},
        )

        self.assertContains(response, "Baby spinach")
        self.assertEqual(response.context["result_count"], 1)

    def test_inventory_sorts_items_without_expiry_after_dated_items(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse("pantry:item_list"))
        listed_items = list(response.context["items"])

        self.assertEqual(listed_items[0], self.expiring_item)
        self.assertEqual(listed_items[-1], self.no_expiry_item)

    def test_inventory_actions_render_viewport_popovers(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse("pantry:item_list"))

        self.assertContains(response, f'popovertarget="item-actions-{self.expiring_item.pk}"')
        self.assertContains(response, f'id="item-actions-{self.expiring_item.pk}" popover="auto"')
        self.assertContains(response, "pantry/action-menu.js")

    def test_demo_seed_is_repeatable_and_adds_activity(self):
        call_command("seed_demo", username=self.owner.username, verbosity=0)
        call_command("seed_demo", username=self.owner.username, verbosity=0)

        self.assertEqual(PantryItem.objects.filter(owner=self.owner).count(), 13)
        self.assertEqual(ItemActivity.objects.filter(owner=self.owner).count(), 2)
