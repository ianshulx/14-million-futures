import pytest
from rest_framework.test import APIClient
from roster.models import Character
from simulator.services.engine import BattleEngine


@pytest.fixture
def sample_roster(db):
    hero = Character.objects.create(
        name="Test Hero",
        side=Character.Side.HERO,
        gender="Female",
        team_name="Avengers",
        earth_number=616,
        level=Character.Level.ALPHA,
        power=3000,
        strength=70,
        speed=75,
        intelligence=80,
        durability=70,
        combat_skill=80,
        stamina=75,
        attack_type="Cosmic",
        resistance="Physical",
        weakness="Magic",
        special_ability="Flight",
        range="Long",
        role="Attacker",
        is_leader=True,
        teamwork_bonus=15,
        rivals="None",
    )
    villain = Character.objects.create(
        name="Test Villain",
        side=Character.Side.VILLAIN,
        gender="Male",
        team_name="Solo",
        earth_number=616,
        level=Character.Level.DELTA,
        power=500,
        strength=45,
        speed=45,
        intelligence=50,
        durability=45,
        combat_skill=50,
        stamina=50,
        attack_type="Physical",
        resistance="Tech",
        weakness="Cosmic",
        special_ability="None",
        range="Close",
        role="Attacker",
        is_leader=False,
        teamwork_bonus=0,
        rivals="None",
    )
    return hero, villain


def test_scaled_power_compresses_outliers():
    low = BattleEngine._scaled_power(1000)
    high = BattleEngine._scaled_power(1_000_000)
    assert high > low
    assert 0 <= high <= 100


def test_stronger_hero_with_weakness_edge_wins(sample_roster):
    hero, villain = sample_roster
    result = BattleEngine.simulate([hero], [villain], {"location": "Space"}, iterations=500)
    assert result["hero_win_rate"] == 100.0
    assert result["avg_hero_score"] > result["avg_villain_score"]


def test_random_simulate_rejects_invalid_team_size(db):
    client = APIClient()
    res = client.post("/api/simulate/random/", {"n_heroes": 10}, format="json")
    assert res.status_code == 400