"""Las partidas y las tandas de estrategia guardadas con la rendición como sí/no pasan a los tres modos:
sí era la rendición temprana y no, sin rendición."""

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

GAME_BEFORE = ("game", "0002_round_engine_state_and_early_surrender")
GAME_AFTER = ("game", "0003_surrender_modes")
TRAINING_BEFORE = ("training", "0001_initial")
TRAINING_AFTER = ("training", "0002_surrender_modes")
USERS = ("users", "0002_experience_level_and_balance_transactions")


def migrate(targets):
    executor = MigrationExecutor(connection)
    executor.migrate(targets)
    executor.loader.build_graph()
    return executor.loader.project_state(targets).apps


@pytest.mark.django_db(transaction=True)
def test_los_booleanos_pasan_a_modos():
    old = migrate([GAME_BEFORE, TRAINING_BEFORE, USERS])
    User = old.get_model("users", "User")
    user = User.objects.create(username="antiguo", email="antiguo@example.com", experience_level="basic")
    GameSession = old.get_model("game", "GameSession")
    with_surrender = GameSession.objects.create(user_id=user.pk, surrender=True).pk
    without = GameSession.objects.create(user_id=user.pk, surrender=False).pk
    TrainingSession = old.get_model("training", "TrainingSession")
    rules = {"decks": 6, "dealer_hits_soft_17": False, "double_after_split": True}
    t_with = TrainingSession.objects.create(user_id=user.pk, mode="basic_strategy", settings={**rules, "surrender": True}).pk
    t_without = TrainingSession.objects.create(
        user_id=user.pk, mode="basic_strategy", settings={**rules, "surrender": False}
    ).pk
    t_other = TrainingSession.objects.create(user_id=user.pk, mode="true_count", settings={"decks": 6}).pk

    new = migrate([GAME_AFTER, TRAINING_AFTER, USERS])
    GameSession = new.get_model("game", "GameSession")
    assert GameSession.objects.get(pk=with_surrender).surrender == "early"
    assert GameSession.objects.get(pk=without).surrender == "none"
    TrainingSession = new.get_model("training", "TrainingSession")
    assert TrainingSession.objects.get(pk=t_with).settings == {**rules, "surrender": "early"}
    assert TrainingSession.objects.get(pk=t_without).settings == {**rules, "surrender": "none"}
    assert TrainingSession.objects.get(pk=t_other).settings == {"decks": 6}

    migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())
