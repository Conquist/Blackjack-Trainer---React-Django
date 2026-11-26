from rest_framework import serializers


class TableRulesSerializer(serializers.Serializer):
    decks = serializers.IntegerField(min_value=1, max_value=8)
    dealer_hits_soft_17 = serializers.BooleanField()
    blackjack_payout = serializers.ChoiceField(choices=["3:2", "6:5"])
    double_after_split = serializers.BooleanField()
    surrender = serializers.BooleanField()
    insurance = serializers.BooleanField()
    max_splits = serializers.IntegerField(min_value=0, max_value=4)
    penetration = serializers.FloatField(min_value=0.5, max_value=0.9)
    min_bet = serializers.IntegerField(min_value=1)
    max_bet = serializers.IntegerField(min_value=1)
