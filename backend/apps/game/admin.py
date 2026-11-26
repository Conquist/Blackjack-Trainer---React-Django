from django.contrib import admin

from .models import Decision, GameSession, Hand, Round


@admin.register(GameSession)
class GameSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "decks", "blackjack_payout", "surrender", "started_at")


@admin.register(Round)
class RoundAdmin(admin.ModelAdmin):
    list_display = ("id", "session", "number", "status", "net_result")


@admin.register(Hand)
class HandAdmin(admin.ModelAdmin):
    list_display = ("id", "round", "index", "bet", "outcome", "payout")


@admin.register(Decision)
class DecisionAdmin(admin.ModelAdmin):
    list_display = ("hand", "player_total", "dealer_upcard", "action", "correct_action", "is_correct")
    list_filter = ("is_correct", "action")
