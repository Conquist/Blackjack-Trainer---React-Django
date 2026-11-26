from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import BalanceTransaction, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Blackjack Trainer", {"fields": ("virtual_balance", "experience_level")}),
    )
    list_display = ("username", "email", "virtual_balance", "experience_level", "is_staff")


@admin.register(BalanceTransaction)
class BalanceTransactionAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "kind", "amount", "balance_after")
    list_filter = ("kind",)
