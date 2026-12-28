from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        FARMER = "farmer", "Farmer"

    class Language(models.TextChoices):
        ENGLISH = "en", "English"
        KHMER = "km", "Khmer"

    username = models.CharField(
        max_length=150,
        unique=True,
        validators=[],
        help_text="Required. 150 characters or fewer.",
        error_messages={
            "unique": "A user with that username already exists.",
        },
    )
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.FARMER,
    )
    language = models.CharField(
        max_length=5,
        choices=Language.choices,
        default=Language.ENGLISH,
    )
    terms_accepted = models.BooleanField(default=False)

    def is_admin(self):
        return self.role == self.Role.ADMIN
