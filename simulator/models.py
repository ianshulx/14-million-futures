from django.db import models


class SimulationRun(models.Model):
    heroes = models.JSONField()          # list of hero names (1-6)
    villains = models.JSONField()        # list of villain names (1-4)
    conditions = models.JSONField()      # universe, location, preparation, surprise
    iterations = models.IntegerField(default=1000)
    hero_win_rate = models.FloatField()
    villain_win_rate = models.FloatField()
    avg_hero_score = models.FloatField()
    avg_villain_score = models.FloatField()
    reasons = models.JSONField()         # plain-English drivers behind the result
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{len(self.heroes)}v{len(self.villains)} | Hero Win: {self.hero_win_rate:.1f}%"