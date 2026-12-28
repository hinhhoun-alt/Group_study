from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from io import BytesIO
from unittest.mock import patch
from django.urls import reverse
from django.core.management import call_command
from django.utils import timezone
from datetime import timedelta

from accounts.models import User
from .models import (
    Animal,
    AIDetectionHistory,
    ChatMessage,
    ChatSession,
    FarmingSchedule,
    Notification,
    AuditLog,
    Disease,
    Product,
    Sale,
    SaleDetail,
    Species,
    Vegetable,
    VegetableCategory,
    VegetableType,
)


class FarmOwnershipTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner",
            email="owner@example.com",
            password="Strong-Test-Password-42",
        )
        self.other = User.objects.create_user(
            username="other",
            email="other@example.com",
            password="Strong-Test-Password-42",
        )
        self.species = Species.objects.create(name_en="Chicken")
        self.animal = Animal.objects.create(
            owner=self.owner,
            species=self.species,
            name_or_tag="CH-001",
            gender=Animal.Gender.FEMALE,
        )

    def test_owner_can_view_animal(self):
        self.client.force_login(self.owner)
        response = self.client.get(
            reverse("farm:animal_detail", args=[self.animal.pk])
        )
        self.assertEqual(response.status_code, 200)

    def test_other_farmer_cannot_view_animal(self):
        self.client.force_login(self.other)
        response = self.client.get(
            reverse("farm:animal_detail", args=[self.animal.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_owner_can_create_animal(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("farm:animal_add"),
            {
                "species": self.species.pk,
                "name_or_tag": "CH-002",
                "breed": "Local",
                "gender": "female",
                "age_months": 5,
                "quantity": 12,
                "status": "active",
                "feeding_notes": "Morning feed",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            Animal.objects.get(name_or_tag="CH-002").owner,
            self.owner,
        )


class FarmTypeSelectionTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="type-owner",
            email="type-owner@example.com",
            password="Strong-Test-Password-42",
        )
        self.client.force_login(self.owner)

    def test_seeded_type_lists_have_100_entries(self):
        self.assertEqual(Species.objects.count(), 100)
        self.assertEqual(VegetableType.objects.count(), 100)

    def test_farmer_can_create_vegetable_with_a_seeded_type(self):
        category = VegetableCategory.objects.get(name_en="Leafy vegetables")
        vegetable_type = VegetableType.objects.get(name_en="Tomato")

        response = self.client.get(reverse("farm:vegetable_add"))
        self.assertContains(response, "Tomato")

        response = self.client.post(
            reverse("farm:vegetable_add"),
            {
                "category": category.pk,
                "name": vegetable_type.pk,
                "plot_name": "North plot",
                "area_sqm": "20.00",
            },
        )

        self.assertEqual(response.status_code, 302)
        vegetable = Vegetable.objects.get(owner=self.owner)
        self.assertEqual(vegetable.name, vegetable_type)

    def test_admin_can_create_vegetable(self):
        admin = User.objects.create_superuser(
            username="vegetable-admin",
            email="vegetable-admin@example.com",
            password="Strong-Test-Password-42",
            role=User.Role.ADMIN,
        )
        category = VegetableCategory.objects.get(name_en="Leafy vegetables")
        vegetable_type = VegetableType.objects.get(name_en="Tomato")
        self.client.force_login(admin)

        response = self.client.post(
            reverse("admin:farm_vegetable_add"),
            {
                "owner": admin.pk,
                "category": category.pk,
                "name": vegetable_type.pk,
                "plot_name": "North plot",
                "area_sqm": "0.03",
                "_save": "Save",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Vegetable.objects.filter(owner=admin, name=vegetable_type).exists()
        )


class SalesTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="seller",
            email="seller@example.com",
            password="Strong-Test-Password-42",
        )
        self.product = Product.objects.create(
            owner=self.owner,
            name="Eggs",
            category="Egg",
            unit="piece",
            unit_price="2.50",
            stock_quantity="10",
        )

    def test_sale_reduces_stock_and_records_total(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("farm:sale_create"),
            {
                "customer": "",
                "sale_date": "2026-12-06T10:00",
                "payment_status": "paid",
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "0",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-product": str(self.product.pk),
                "items-0-quantity": "4",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.product.refresh_from_db()
        self.assertEqual(str(self.product.stock_quantity), "6.00")
        sale = Sale.objects.get(owner=self.owner)
        self.assertEqual(str(sale.total_amount), "10.00")

    def test_sale_blocks_quantity_above_stock(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("farm:sale_create"),
            {
                "customer": "",
                "sale_date": "2026-12-06T10:00",
                "payment_status": "paid",
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "0",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-product": str(self.product.pk),
                "items-0-quantity": "11",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(str(self.product.stock_quantity), "10.00")
        self.assertFalse(Sale.objects.exists())


class StorefrontTests(TestCase):
    def setUp(self):
        self.farmer = User.objects.create_user(
            username="market-farmer",
            full_name="Market Farmer",
            email="market@example.com",
            password="Strong-Test-Password-42",
        )
        self.produce = Product.objects.create(
            owner=self.farmer,
            name="Tomatoes",
            category="Vegetables",
            unit="kg",
            unit_price="2.50",
            stock_quantity="10",
        )

    def test_public_shop_lists_in_stock_fruit_vegetables_and_meals(self):
        Product.objects.create(
            owner=self.farmer,
            name="Apples",
            category="Fruit",
            unit="kg",
            unit_price="3.00",
            stock_quantity="5",
        )
        Product.objects.create(
            owner=self.farmer,
            name="Out of stock",
            category="Vegetable",
            unit="kg",
            unit_price="1.00",
            stock_quantity="0",
        )
        Product.objects.create(
            owner=self.farmer,
            name="Eggs",
            category="Eggs",
            unit="dozen",
            unit_price="4.00",
            stock_quantity="3",
        )
        Product.objects.create(
            owner=self.farmer,
            name="Farm lunch",
            category="Meals",
            unit="portion",
            unit_price="5.00",
            stock_quantity="4",
        )

        response = self.client.get(reverse("storefront"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tomatoes")
        self.assertContains(response, "Apples")
        self.assertContains(response, "Farm lunch")
        self.assertNotContains(response, "Out of stock")
        self.assertNotContains(response, "Eggs")

    def test_public_shop_filters_meals_category(self):
        Product.objects.create(
            owner=self.farmer,
            name="Farm lunch",
            category="Meals",
            unit="portion",
            unit_price="5.00",
            stock_quantity="4",
        )

        response = self.client.get(
            reverse("storefront"),
            {"category": "meals"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Farm lunch")
        self.assertNotContains(response, "Tomatoes")

    def test_checkout_creates_farmer_sale_and_reduces_inventory(self):
        session = self.client.session
        session["store_cart"] = {str(self.produce.pk): "2.00"}
        session.save()

        self.assertEqual(self.client.get(reverse("store_cart")).status_code, 200)
        checkout_url = reverse("store_checkout", args=[self.farmer.pk])
        self.assertEqual(self.client.get(checkout_url).status_code, 200)
        response = self.client.post(
            checkout_url,
            {
                "name": "Fresh Buyer",
                "phone": "012345678",
                "address": "Farm Road",
            },
        )

        self.assertRedirects(response, reverse("storefront"))
        sale = Sale.objects.get(owner=self.farmer)
        self.assertEqual(sale.payment_status, Sale.PaymentStatus.UNPAID)
        self.assertEqual(str(sale.total_amount), "5.00")
        self.assertEqual(sale.customer.name, "Fresh Buyer")
        detail = SaleDetail.objects.get(sale=sale, product=self.produce)
        self.assertEqual(str(detail.quantity), "2.00")
        self.produce.refresh_from_db()
        self.assertEqual(str(self.produce.stock_quantity), "8.00")
        self.assertTrue(Notification.objects.filter(owner=self.farmer).exists())
        self.assertTrue(AuditLog.objects.filter(entity="storefront_order").exists())

    def test_checkout_rejects_cart_when_stock_is_no_longer_available(self):
        session = self.client.session
        session["store_cart"] = {str(self.produce.pk): "11.00"}
        session.save()

        response = self.client.post(
            reverse("store_checkout", args=[self.farmer.pk]),
            {
                "name": "Fresh Buyer",
                "phone": "012345678",
                "address": "Farm Road",
            },
        )

        self.assertRedirects(response, reverse("store_cart"))
        self.assertFalse(Sale.objects.exists())
        self.produce.refresh_from_db()
        self.assertEqual(str(self.produce.stock_quantity), "10.00")


class DashboardTests(TestCase):
    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("farm:dashboard"))
        self.assertEqual(response.status_code, 302)

    def test_owner_sees_dashboard_summary(self):
        owner = User.objects.create_user(
            username="dashboard-owner",
            email="dashboard@example.com",
            password="Strong-Test-Password-42",
        )
        species = Species.objects.create(name_en="Chicken")
        Animal.objects.create(
            owner=owner,
            species=species,
            name_or_tag="Dash Chicken",
            gender=Animal.Gender.MIXED,
            quantity=7,
        )
        self.client.force_login(owner)
        response = self.client.get(reverse("farm:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_animals"], 7)


class DiseaseDetectionTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="detector",
            email="detector@example.com",
            password="Strong-Test-Password-42",
        )
        self.disease = Disease.objects.create(
            name_en="Leaf Spot",
            target_type=Disease.TargetType.VEGETABLE,
            symptoms="Dark spots",
            severity=Disease.Severity.MEDIUM,
            needs_expert=False,
        )

    def make_image(self):
        buffer = BytesIO()
        image = Image.new("RGB", (300, 300))
        pixels = image.load()
        for y in range(300):
            for x in range(300):
                pixels[x, y] = (
                    40 + (x * 2) % 100,
                    60 + (y * 2) % 120,
                    40 + ((x + y) * 2) % 100,
                )
        image.save(buffer, format="PNG")
        return SimpleUploadedFile(
            "plant.png",
            buffer.getvalue(),
            content_type="image/png",
        )

    @patch("farm.views.call_model_service")
    def test_detection_below_threshold_is_uncertain(self, mock_service):
        mock_service.return_value = {
            "disease_id": self.disease.pk,
            "confidence": 45,
        }
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("farm:detection_create"),
            {
                "target_type": "vegetable",
                "image": self.make_image(),
            },
        )
        self.assertEqual(response.status_code, 302)
        detection = AIDetectionHistory.objects.get(owner=self.owner)
        self.assertEqual(detection.confidence, 45)
        self.assertTrue(detection.expert_warning)

    @patch("farm.views.call_model_service")
    def test_detection_above_threshold_saves_result(self, mock_service):
        mock_service.return_value = {
            "disease_id": self.disease.pk,
            "confidence": 82,
        }
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("farm:detection_create"),
            {
                "target_type": "vegetable",
                "image": self.make_image(),
            },
        )
        self.assertEqual(response.status_code, 302)
        detection = AIDetectionHistory.objects.get(owner=self.owner)
        self.assertEqual(detection.disease, self.disease)
        self.assertEqual(detection.confidence, 82)


class ChatTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="chat-farmer",
            email="chat@example.com",
            password="Strong-Test-Password-42",
        )
        self.client.force_login(self.owner)

    def test_farming_question_saves_chat_messages(self):
        response = self.client.post(
            reverse("farm:chat"),
            {
                "language": "en",
                "message": "How often should I water lettuce?",
            },
        )
        self.assertEqual(response.status_code, 302)
        session = ChatSession.objects.get(owner=self.owner)
        self.assertEqual(session.messages.count(), 2)
        self.assertEqual(
            session.messages.filter(role=ChatMessage.Role.USER).count(),
            1,
        )

    def test_non_farming_question_is_redirected(self):
        self.client.post(
            reverse("farm:chat"),
            {
                "language": "en",
                "message": "Tell me a joke",
            },
        )
        message = ChatMessage.objects.filter(
            role=ChatMessage.Role.ASSISTANT
        ).get()
        self.assertIn("farming", message.message.lower())

    def test_khmer_farming_question_is_supported(self):
        self.client.post(
            reverse("farm:chat"),
            {
                "language": "km",
                "message": "តើសត្វមានជំងឺយ៉ាងដូចម្តេច",
            },
        )
        session = ChatSession.objects.get(owner=self.owner)
        assistant = session.messages.filter(
            role=ChatMessage.Role.ASSISTANT
        ).get()
        self.assertEqual(assistant.language, "km")


class ScheduleListTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="schedule-owner",
            email="schedule-owner@example.com",
            password="Strong-Test-Password-42",
        )
        self.client.force_login(self.owner)
        self.schedule = FarmingSchedule.objects.create(
            owner=self.owner,
            activity_type=FarmingSchedule.ActivityType.WATERING,
            title="Water the garden",
            due_datetime=timezone.now() + timedelta(days=1),
        )

    def test_schedule_list_marks_past_pending_activities_overdue(self):
        self.schedule.due_datetime = timezone.now() - timedelta(hours=1)
        self.schedule.save(update_fields=["due_datetime"])

        response = self.client.get(reverse("farm:schedule_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Overdue")
        self.schedule.refresh_from_db()
        self.assertEqual(self.schedule.status, FarmingSchedule.Status.OVERDUE)

    def test_owner_can_mark_schedule_done(self):
        response = self.client.post(
            reverse("farm:schedule_complete", args=[self.schedule.pk])
        )

        self.assertRedirects(response, reverse("farm:schedule_list"))
        self.schedule.refresh_from_db()
        self.assertEqual(self.schedule.status, FarmingSchedule.Status.DONE)

    def test_farmer_cannot_mark_another_owners_schedule_done(self):
        other = User.objects.create_user(
            username="other-schedule-owner",
            email="other-schedule-owner@example.com",
            password="Strong-Test-Password-42",
        )
        other_schedule = FarmingSchedule.objects.create(
            owner=other,
            activity_type=FarmingSchedule.ActivityType.FEEDING,
            title="Feed animals",
            due_datetime=timezone.now() + timedelta(days=1),
        )

        response = self.client.post(
            reverse("farm:schedule_complete", args=[other_schedule.pk])
        )

        self.assertEqual(response.status_code, 404)
        other_schedule.refresh_from_db()
        self.assertEqual(other_schedule.status, FarmingSchedule.Status.PENDING)


class NotificationTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="reminder-owner",
            email="reminder@example.com",
            password="Strong-Test-Password-42",
        )
        self.client.force_login(self.owner)

    def test_process_reminders_marks_due_schedule_overdue(self):
        schedule = FarmingSchedule.objects.create(
            owner=self.owner,
            activity_type=FarmingSchedule.ActivityType.WATERING,
            title="Water lettuce",
            due_datetime=timezone.now() - timedelta(hours=1),
        )
        call_command("process_reminders")
        schedule.refresh_from_db()
        self.assertEqual(schedule.status, FarmingSchedule.Status.OVERDUE)
        notification = Notification.objects.get(owner=self.owner)
        self.assertIn("Water lettuce", notification.message)

    def test_notification_mark_read(self):
        notification = Notification.objects.create(
            owner=self.owner,
            notification_type=Notification.Type.SYSTEM,
            message="Test reminder",
        )
        response = self.client.post(
            reverse("farm:notification_read", args=[notification.pk])
        )
        self.assertEqual(response.status_code, 302)
        notification.refresh_from_db()
        self.assertTrue(notification.is_read)


class AuditLogTests(TestCase):
    def test_admin_can_view_audit_log(self):
        admin = User.objects.create_superuser(
            username="audit-admin",
            email="audit-admin@example.com",
            password="Strong-Test-Password-42",
            role=User.Role.ADMIN,
        )
        AuditLog.objects.create(
            actor=admin,
            action="create",
            entity="sale",
            entity_id="12",
        )
        self.client.force_login(admin)
        response = self.client.get(reverse("farm:audit_log"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "sale")

    def test_audit_entries_are_append_only(self):
        admin = User.objects.create_superuser(
            username="append-admin",
            email="append-admin@example.com",
            password="Strong-Test-Password-42",
            role=User.Role.ADMIN,
        )
        log = AuditLog.objects.create(
            actor=admin,
            action="create",
            entity="animal",
        )
        with self.assertRaises(ValueError):
            log.action = "changed"
            log.save()
        with self.assertRaises(ValueError):
            log.delete()
