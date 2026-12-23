from django.db import models


class Character(models.Model):
    class Side(models.TextChoices):
        HERO = "HERO", "Hero"
        VILLAIN = "VILLAIN", "Villain"

    class Level(models.TextChoices):
        DELTA = "Delta", "Delta"
        BETA = "Beta", "Beta"
        ALPHA = "Alpha", "Alpha"
        OMEGA = "Omega", "Omega"

    name = models.CharField(max_length=120)
    side = models.CharField(max_length=10, choices=Side.choices)
    gender = models.CharField(max_length=20)
    team_name = models.CharField(max_length=120)
    earth_number = models.IntegerField(default=616)
    level = models.CharField(max_length=10, choices=Level.choices)
    power = models.IntegerField()
    strength = models.IntegerField()
    speed = models.IntegerField()
    intelligence = models.IntegerField()
    durability = models.IntegerField()
    combat_skill = models.IntegerField()
    stamina = models.IntegerField()
    attack_type = models.CharField(max_length=30)
    resistance = models.CharField(max_length=30)
    weakness = models.CharField(max_length=30)
    special_ability = models.CharField(max_length=200, default="None")
    range = models.CharField(max_length=20)
    role = models.CharField(max_length=40)
    is_leader = models.BooleanField(default=False)
    teamwork_bonus = models.IntegerField(default=0)
    rivals = models.TextField(default="None")

    class Meta:
        unique_together = ("name", "side")
        ordering = ["-power", "name"]

    def __str__(self):
        return f"[{self.side}] {self.name} ({self.level} - {self.power})"


class BattleCondition(models.Model):
    parameter = models.CharField(max_length=40)
    option = models.CharField(max_length=80)
    attack_type_affected = models.CharField(max_length=40)
    modifier_percent = models.CharField(max_length=30)
    notes = models.TextField(blank=True, default="")

    def __str__(self):
        return f"{self.parameter}: {self.option} ({self.attack_type_affected} {self.modifier_percent}%)"