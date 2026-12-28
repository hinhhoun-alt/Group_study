from django.test import TestCase
from django.urls import reverse

from .models import User


class AccountTests(TestCase):
    def test_username_may_contain_spaces(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "Henh Houn21",
                "full_name": "Henh Houn",
                "email": "henh@example.com",
                "phone": "012345678",
                "password1": "Strong-Test-Password-42",
                "password2": "Strong-Test-Password-42",
                "language": "en",
                "terms_accepted": "on",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username="Henh Houn21").exists())

    def test_farmer_can_register(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "farmer1",
                "full_name": "Test Farmer",
                "email": "farmer1@example.com",
                "phone": "012345678",
                "password1": "Strong-Test-Password-42",
                "password2": "Strong-Test-Password-42",
                "language": "en",
                "terms_accepted": "on",
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="farmer1")
        self.assertEqual(user.role, User.Role.FARMER)
        self.assertTrue(user.terms_accepted)

    def test_farmer_cannot_manage_users(self):
        farmer = User.objects.create_user(
            username="farmer",
            email="farmer@example.com",
            password="Strong-Test-Password-42",
        )
        self.client.force_login(farmer)
        response = self.client.get(reverse("accounts:user_management"))
        self.assertEqual(response.status_code, 302)

    def test_admin_can_deactivate_another_user(self):
        admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="Strong-Test-Password-42",
            role=User.Role.ADMIN,
        )
        farmer = User.objects.create_user(
            username="farmer",
            email="farmer@example.com",
            password="Strong-Test-Password-42",
        )
        self.client.force_login(admin)
        response = self.client.post(
            reverse("accounts:set_user_active", args=[farmer.pk, 0])
        )
        self.assertEqual(response.status_code, 302)
        farmer.refresh_from_db()
        self.assertFalse(farmer.is_active)
