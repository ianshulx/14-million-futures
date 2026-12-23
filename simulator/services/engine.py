from collections import Counter
import numpy as np

from roster.models import BattleCondition, Character


class BattleEngine:
    POWER_WEIGHT = 0.55
    SKILL_WEIGHT = 0.45
    WEAKNESS_BONUS = 0.15
    RESISTANCE_PENALTY = -0.10
    LEADER_BONUS = 0.05
    RIVALRY_PENALTY = -0.10
    VILLAIN_BETRAYAL_PROB = 0.15
    LUCK_RANGE = 0.10  # +/- 10%

    @staticmethod
    def _scaled_power(power: int) -> float:
        """Compress raw power (300 to 1,000,000) onto a ~0-100 scale via log10."""
        return float(np.clip((np.log10(max(power, 1)) - 2.0) / 4.0 * 100.0, 0.0, 100.0))

    @staticmethod
    def _skill_average(char: Character) -> float:
        return float(
            np.mean([
                char.strength,
                char.speed,
                char.intelligence,
                char.durability,
                char.combat_skill,
                char.stamina,
            ])
        )

    @classmethod
    def character_base_score(cls, char: Character) -> float:
        return (
            cls.POWER_WEIGHT * cls._scaled_power(char.power)
            + cls.SKILL_WEIGHT * cls._skill_average(char)
        )

    @staticmethod
    def _dominant_attack_type(chars: list[Character]) -> str:
        counts = Counter(c.attack_type for c in chars)
        return counts.most_common(1)[0][0]

    @staticmethod
    def _has_rivalry(chars: list[Character]) -> bool:
        names = {c.name.strip().lower() for c in chars}
        for c in chars:
            if not c.rivals or c.rivals == "None":
                continue
            rival_list = {r.strip().lower() for r in c.rivals.split(";")}
            if rival_list.intersection(names - {c.name.strip().lower()}):
                return True
        return False

    @classmethod
    def _team_synergy_modifier(cls, chars: list[Character]) -> tuple[float, list[str]]:
        mod = 0.0
        notes = []

        # Shared team bonus
        team_counts = Counter(c.team_name for c in chars if c.team_name and c.team_name != "Solo")
        shared_teams = {team for team, cnt in team_counts.items() if cnt >= 2}
        if shared_teams:
            bonus = sum(c.teamwork_bonus for c in chars if c.team_name in shared_teams) / 100.0
            # Cap extreme stacking so 6 teammates stay balanced
            capped = min(bonus, 0.40)
            mod += capped
            notes.append(f"Team synergy (+{capped * 100:.0f}% from {', '.join(sorted(shared_teams))})")

        # Leadership bonus
        if any(c.is_leader for c in chars):
            mod += cls.LEADER_BONUS
            notes.append(f"Leader bonus (+{cls.LEADER_BONUS * 100:.0f}%)")

        # Rivalry penalty
        if cls._has_rivalry(chars):
            mod += cls.RIVALRY_PENALTY
            notes.append(f"Internal rivalry ({cls.RIVALRY_PENALTY * 100:.0f}%)")

        return mod, notes

    @classmethod
    def _matchup_modifier(cls, attackers: list[Character], defenders: list[Character]) -> tuple[float, list[str]]:
        atk_type = cls._dominant_attack_type(attackers)
        weak_hits = sum(1 for d in defenders if d.weakness == atk_type)
        res_hits = sum(1 for d in defenders if d.resistance == atk_type)

        mod = 0.0
        notes = []
        if weak_hits > 0:
            pct = cls.WEAKNESS_BONUS * (weak_hits / len(defenders))
            mod += pct
            notes.append(f"{atk_type} attacks hit weakness on {weak_hits}/{len(defenders)} foes (+{pct * 100:.1f}%)")
        if res_hits > 0:
            pct = cls.RESISTANCE_PENALTY * (res_hits / len(defenders))
            mod += pct
            notes.append(f"{atk_type} attacks resisted by {res_hits}/{len(defenders)} foes ({pct * 100:.1f}%)")
        return mod, notes

    @staticmethod
    def _condition_modifier(
        chars: list[Character],
        conditions: dict,
        side_label: str,
        opp_avg_speed: float,
    ) -> tuple[float, list[str]]:
        mod = 0.0
        notes = []
        atk_types = [c.attack_type for c in chars]
        dom_atk = Counter(atk_types).most_common(1)[0][0]

        rules = BattleCondition.objects.all()

        # Universe & Location modifiers
        for param in ("universe", "location"):
            chosen = str(conditions.get(param, ""))
            if not chosen:
                continue
            for r in rules.filter(parameter=param, option=chosen):
                if r.attack_type_affected in ("All", dom_atk):
                    try:
                        val = float(r.modifier_percent) / 100.0
                    except ValueError:
                        continue
                    if val != 0:
                        mod += val
                        notes.append(f"{param.title()} '{chosen}' ({r.attack_type_affected}: {val * 100:+.0f}%)")

        # Preparation modifier
        prep = conditions.get("preparation", "Neither")
        if side_label == "HERO" and prep == "Heroes prepared":
            mod += 0.10
            notes.append("Heroes prepared (+10%)")
        elif side_label == "VILLAIN" and prep == "Villains prepared":
            mod += 0.10
            notes.append("Villains prepared (+10%)")

        # Surprise modifier
        surprise = conditions.get("surprise", "Speed decides")
        if side_label == "HERO" and surprise == "Heroes attack first":
            mod += 0.05
            notes.append("Heroes struck first (+5%)")
        elif side_label == "VILLAIN" and surprise == "Villains attack first":
            mod += 0.05
            notes.append("Villains struck first (+5%)")
        elif surprise == "Speed decides":
            own_speed = float(np.mean([c.speed for c in chars]))
            if own_speed > opp_avg_speed:
                mod += 0.05
                notes.append(f"Faster average speed ({own_speed:.1f} vs {opp_avg_speed:.1f}: +5%)")

        return mod, notes

    @classmethod
    def pick_random_matchup(cls, n_heroes: int | None = None, n_villains: int | None = None):
        rng = np.random.default_rng()
        if n_heroes is None:
            n_heroes = int(rng.integers(1, 7))   # 1 to 6
        if n_villains is None:
            n_villains = int(rng.integers(1, 5)) # 1 to 4

        heroes = list(Character.objects.filter(side=Character.Side.HERO).order_by("?")[:n_heroes])
        hero_names = {h.name for h in heroes}
        # Avoid same character fighting themselves (e.g. Magneto vs Magneto)
        villains = list(
            Character.objects.filter(side=Character.Side.VILLAIN)
            .exclude(name__in=hero_names)
            .order_by("?")[:n_villains]
        )

        def pick_opt(param: str, fallback: str) -> str:
            opts = list(
                BattleCondition.objects.filter(parameter=param)
                .values_list("option", flat=True)
                .distinct()
            )
            return str(rng.choice(opts)) if opts else fallback

        conditions = {
            "universe": pick_opt("universe", "616"),
            "location": pick_opt("location", "City"),
            "preparation": pick_opt("preparation", "Neither"),
            "surprise": pick_opt("surprise", "Speed decides"),
        }
        return heroes, villains, conditions

    @classmethod
    def simulate(
        cls,
        heroes: list[Character],
        villains: list[Character],
        conditions: dict,
        iterations: int = 1000,
    ) -> dict:
        rng = np.random.default_rng()

        hero_base = sum(cls.character_base_score(h) for h in heroes)
        villain_base = sum(cls.character_base_score(v) for v in villains)

        hero_syn, hero_syn_notes = cls._team_synergy_modifier(heroes)
        villain_syn, villain_syn_notes = cls._team_synergy_modifier(villains)

        hero_match, hero_match_notes = cls._matchup_modifier(heroes, villains)
        villain_match, villain_match_notes = cls._matchup_modifier(villains, heroes)

        hero_avg_spd = float(np.mean([h.speed for h in heroes]))
        villain_avg_spd = float(np.mean([v.speed for v in villains]))

        hero_cond, hero_cond_notes = cls._condition_modifier(heroes, conditions, "HERO", villain_avg_spd)
        villain_cond, villain_cond_notes = cls._condition_modifier(villains, conditions, "VILLAIN", hero_avg_spd)

        hero_det = hero_base * (1.0 + hero_syn + hero_match + hero_cond)
        villain_det = villain_base * (1.0 + villain_syn + villain_match + villain_cond)

        # Vectorized Monte Carlo rolls (+/- 10% luck)
        hero_luck = rng.uniform(1.0 - cls.LUCK_RANGE, 1.0 + cls.LUCK_RANGE, size=iterations)
        villain_luck = rng.uniform(1.0 - cls.LUCK_RANGE, 1.0 + cls.LUCK_RANGE, size=iterations)

        hero_scores = hero_det * hero_luck
        villain_scores = villain_det * villain_luck

        # Villain betrayal check: if villains have rivalry, 15% chance one villain sits out
        betrayal_rate = 0.0
        if cls._has_rivalry(villains) and len(villains) > 1:
            betrayed = rng.random(size=iterations) < cls.VILLAIN_BETRAYAL_PROB
            weakest_villain_score = min(cls.character_base_score(v) for v in villains)
            drop_ratio = weakest_villain_score / max(villain_base, 1.0)
            villain_scores = np.where(betrayed, villain_scores * (1.0 - drop_ratio), villain_scores)
            betrayal_rate = float(np.mean(betrayed) * 100.0)

        hero_wins = hero_scores >= villain_scores
        hero_win_rate = float(np.mean(hero_wins) * 100.0)
        villain_win_rate = 100.0 - hero_win_rate

        reasons = [
            f"Base score (55% scaled power + 45% skills): Heroes {hero_base:.1f} vs Villains {villain_base:.1f}",
            *hero_syn_notes,
            *hero_match_notes,
            *hero_cond_notes,
            *[f"[Villains] {n}" for n in villain_syn_notes],
            *[f"[Villains] {n}" for n in villain_match_notes],
            *[f"[Villains] {n}" for n in villain_cond_notes],
        ]
        if betrayal_rate > 0:
            reasons.append(f"Villain betrayal triggered in {betrayal_rate:.1f}% of futures")

        return {
            "heroes": [h.name for h in heroes],
            "villains": [v.name for v in villains],
            "conditions": conditions,
            "iterations": iterations,
            "hero_win_rate": round(hero_win_rate, 2),
            "villain_win_rate": round(villain_win_rate, 2),
            "avg_hero_score": round(float(np.mean(hero_scores)), 2),
            "avg_villain_score": round(float(np.mean(villain_scores)), 2),
            "betrayal_rate": round(betrayal_rate, 2),
            "reasons": reasons,
        }