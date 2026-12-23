from django.db.models import Avg
from pydantic import ValidationError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from roster.models import Character
from simulator.models import SimulationRun
from simulator.schemas import CustomSimulationRequest, RandomSimulationRequest
from simulator.services.analytics import MultiverseAnalytics
from simulator.services.charts import BattleChartGenerator
from simulator.services.engine import BattleEngine


def _build_team_breakdown(characters):
    """Returns team-level stat totals/averages and individual character stat rows."""
    stat_fields = [
        "power",
        "strength",
        "speed",
        "intelligence",
        "durability",
        "combat_skill",
        "stamina",
    ]
    members = []
    totals = {field: 0 for field in stat_fields}

    for char in characters:
        row = {
            "id": char.id,
            "name": char.name,
            "level": char.level,
            "attack_type": char.attack_type,
            "role": char.role,
            "team_name": char.team_name,
        }
        for field in stat_fields:
            val = getattr(char, field, 0) or 0
            row[field] = val
            totals[field] += val
        members.append(row)

    count = max(len(characters), 1)
    averages = {field: round(totals[field] / count, 1) for field in stat_fields}

    return {
        "totals": totals,
        "averages": averages,
        "members": members,
    }


class RosterListAPIView(APIView):
    """GET /api/roster/ — Returns all Heroes and Villains with stats for Manual Mode."""

    def get(self, request):
        heroes = Character.objects.filter(side=Character.Side.HERO).order_by("-power")
        villains = Character.objects.filter(side=Character.Side.VILLAIN).order_by("-power")

        def serialize(qs):
            return [
                {
                    "id": c.id,
                    "name": c.name,
                    "level": c.level,
                    "power": c.power,
                    "strength": c.strength,
                    "speed": c.speed,
                    "intelligence": c.intelligence,
                    "durability": c.durability,
                    "combat_skill": c.combat_skill,
                    "stamina": c.stamina,
                    "attack_type": c.attack_type,
                    "role": c.role,
                }
                for c in qs
            ]

        return Response(
            {"heroes": serialize(heroes), "villains": serialize(villains)},
            status=status.HTTP_200_OK,
        )


class RandomSimulateAPIView(APIView):
    def post(self, request):
        try:
            payload = RandomSimulationRequest(**request.data)
        except ValidationError as exc:
            return Response({"error": exc.errors()}, status=status.HTTP_400_BAD_REQUEST)

        heroes, villains, conditions = BattleEngine.pick_random_matchup(
            n_heroes=payload.n_heroes,
            n_villains=payload.n_villains,
        )
        result = BattleEngine.simulate(heroes, villains, conditions, iterations=payload.iterations)

        run = SimulationRun.objects.create(
            heroes=result["heroes"],
            villains=result["villains"],
            conditions=result["conditions"],
            iterations=result["iterations"],
            hero_win_rate=result["hero_win_rate"],
            villain_win_rate=result["villain_win_rate"],
            avg_hero_score=result["avg_hero_score"],
            avg_villain_score=result["avg_villain_score"],
            reasons=result["reasons"],
        )

        chart_b64 = BattleChartGenerator.score_distribution_chart(
            avg_hero=result["avg_hero_score"],
            avg_villain=result["avg_villain_score"],
            hero_win_rate=result["hero_win_rate"],
            iterations=result["iterations"],
        )

        return Response(
            {
                "id": run.id,
                **result,
                "hero_stats": _build_team_breakdown(heroes),
                "villain_stats": _build_team_breakdown(villains),
                "chart_base64": chart_b64,
            },
            status=status.HTTP_200_OK,
        )


class CustomSimulateAPIView(APIView):
    def post(self, request):
        try:
            payload = CustomSimulationRequest(**request.data)
        except ValidationError as exc:
            return Response({"error": exc.errors()}, status=status.HTTP_400_BAD_REQUEST)

        heroes = list(Character.objects.filter(side=Character.Side.HERO, name__in=payload.heroes))
        villains = list(Character.objects.filter(side=Character.Side.VILLAIN, name__in=payload.villains))

        if len(heroes) != len(payload.heroes):
            found = {h.name for h in heroes}
            missing = [n for n in payload.heroes if n not in found]
            return Response({"error": f"Heroes not found: {missing}"}, status=status.HTTP_400_BAD_REQUEST)

        if len(villains) != len(payload.villains):
            found = {v.name for v in villains}
            missing = [n for n in payload.villains if n not in found]
            return Response({"error": f"Villains not found: {missing}"}, status=status.HTTP_400_BAD_REQUEST)

        result = BattleEngine.simulate(heroes, villains, payload.conditions, iterations=payload.iterations)
        chart_b64 = BattleChartGenerator.score_distribution_chart(
            avg_hero=result["avg_hero_score"],
            avg_villain=result["avg_villain_score"],
            hero_win_rate=result["hero_win_rate"],
            iterations=result["iterations"],
        )
        return Response(
            {
                **result,
                "hero_stats": _build_team_breakdown(heroes),
                "villain_stats": _build_team_breakdown(villains),
                "chart_base64": chart_b64,
            },
            status=status.HTTP_200_OK,
        )


class SimulationHistoryAPIView(APIView):
    def get(self, request):
        runs = SimulationRun.objects.all()[:20]
        agg = SimulationRun.objects.aggregate(
            avg_hero_win_rate=Avg("hero_win_rate"),
            avg_villain_win_rate=Avg("villain_win_rate"),
        )
        return Response(
            {
                "total_simulations": SimulationRun.objects.count(),
                "avg_hero_win_rate": round(agg["avg_hero_win_rate"] or 0.0, 2),
                "avg_villain_win_rate": round(agg["avg_villain_win_rate"] or 0.0, 2),
                "recent": [
                    {
                        "id": r.id,
                        "heroes": r.heroes,
                        "villains": r.villains,
                        "conditions": r.conditions,
                        "hero_win_rate": r.hero_win_rate,
                        "villain_win_rate": r.villain_win_rate,
                        "avg_hero_score": r.avg_hero_score,
                        "avg_villain_score": r.avg_villain_score,
                        "created_at": r.created_at,
                    }
                    for r in runs
                ],
            }
        )


class AnalyticsSummaryAPIView(APIView):
    def get(self, request):
        return Response(MultiverseAnalytics.get_summary(), status=status.HTTP_200_OK)
