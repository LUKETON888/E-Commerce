from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from apps.accounts.models import CustomerProfile

User = get_user_model()


class AccountsAuthTests(TestCase):
    def test_registration_creates_user_and_profile(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "alice",
                "first_name": "Alice",
                "last_name": "Smith",
                "email": "alice@example.com",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
            },
        )
        self.assertRedirects(response, reverse("products:home"))
        user = User.objects.get(username="alice")
        self.assertTrue(CustomerProfile.objects.filter(user=user).exists())

    def test_login_and_profile_access(self):
        User.objects.create_user(username="bob", email="bob@example.com", password="Password123!")
        logged_in = self.client.login(username="bob", password="Password123!")
        self.assertTrue(logged_in)
        res = self.client.get(reverse("accounts:profile"))
        self.assertEqual(res.status_code, 200)
