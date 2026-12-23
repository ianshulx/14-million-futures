from pathlib import Path
import pandas as pd
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from roster.models import BattleCondition, Character


class Command(BaseCommand):
    help = "Load cleaned heroes.csv, villains.csv, and battle_conditions.csv into the database"

    @transaction.atomic
    def handle(self, *args, **options):
        data_dir = Path(settings.BASE_DIR) / "data"

        # 1. Load Heroes
        heroes_df = pd.read_csv(data_dir / "heroes.csv", keep_default_na=False)
        hero_count = self._load_characters(heroes_df, Character.Side.HERO, "superhero_name")

        # 2. Load Villains
        villains_df = pd.read_csv(data_dir / "villains.csv", keep_default_na=False)
        villain_count = self._load_characters(villains_df, Character.Side.VILLAIN, "villain_name")

        # 3. Load Battle Conditions (refresh cleanly)
        cond_df = pd.read_csv(data_dir / "battle_conditions.csv", keep_default_na=False)
        BattleCondition.objects.all().delete()
        cond_objs = [
            BattleCondition(
                parameter=str(row["parameter"]).strip(),
                option=str(row["option"]).strip(),
                attack_type_affected=str(row["attack_type_affected"]).strip(),
                modifier_percent=str(row["modifier_percent"]).strip(),
                notes=str(row["notes"]).strip(),
            )
            for _, row in cond_df.iterrows()
        ]
        BattleCondition.objects.bulk_create(cond_objs)

        self.stdout.write(
            self.style.SUCCESS(
                f"Loaded {hero_count} heroes, {villain_count} villains, and {len(cond_objs)} battle conditions."
            )
        )

    def _load_characters(self, df: pd.DataFrame, side: str, name_col: str) -> int:
        count = 0
        for _, row in df.iterrows():
            Character.objects.update_or_create(
                name=str(row[name_col]).strip(),
                side=side,
                defaults={
                    "gender": str(row["gender"]).strip(),
                    "team_name": str(row["team_name"]).strip(),
                    "earth_number": int(row["earth_number"]),
                    "level": str(row["level"]).strip(),
                    "power": int(row["power"]),
                    "strength": int(row["strength"]),
                    "speed": int(row["speed"]),
                    "intelligence": int(row["intelligence"]),
                    "durability": int(row["durability"]),
                    "combat_skill": int(row["combat_skill"]),
                    "stamina": int(row["stamina"]),
                    "attack_type": str(row["attack_type"]).strip(),
                    "resistance": str(row["resistance"]).strip(),
                    "weakness": str(row["weakness"]).strip(),
                    "special_ability": str(row["special_ability"]).strip() or "None",
                    "range": str(row["range"]).strip(),
                    "role": str(row["role"]).strip(),
                    "is_leader": str(row["is_leader"]).strip().lower() == "yes",
                    "teamwork_bonus": int(row["teamwork_bonus"]),
                    "rivals": str(row["rivals"]).strip() or "None",
                },
            )
            count += 1
        return count