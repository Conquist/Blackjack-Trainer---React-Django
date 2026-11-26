from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Blackjack Trainer", {"fields": ("virtual_balance",)}),)
    list_display = ("username", "email", "virtual_balance", "is_staff")
