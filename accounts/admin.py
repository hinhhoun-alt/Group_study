from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class SmartFarmUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        (
            "SmartFarm",
            {
                "fields": (
                    "full_name",
                    "phone",
                    "role",
                    "language",
                    "terms_accepted",
                )
            },
        ),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "SmartFarm",
            {
                "fields": (
                    "email",
                    "full_name",
                    "phone",
                    "role",
                    "language",
                    "terms_accepted",
                )
            },
        ),
    )
    list_display = (
        "username",
        "email",
        "phone",
        "role",
        "is_active",
        "is_staff",
    )

# Register your models here.
