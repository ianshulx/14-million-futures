import base64
import io
import matplotlib
import matplotlib.pyplot as plt
import numpy as np

matplotlib.use("Agg")  # Safe non-GUI backend for Django servers


class BattleChartGenerator:
    @staticmethod
    def score_distribution_chart(
        avg_hero: float,
        avg_villain: float,
        hero_win_rate: float,
        iterations: int,
        luck_range: float = 0.10,
    ) -> str:
        rng = np.random.default_rng(42)
        hero_dist = avg_hero * rng.uniform(1.0 - luck_range, 1.0 + luck_range, size=iterations)
        villain_dist = avg_villain * rng.uniform(1.0 - luck_range, 1.0 + luck_range, size=iterations)

        fig, ax = plt.subplots(figsize=(8, 4.2), facecolor="#0f172a")
        ax.set_facecolor("#1e293b")

        ax.hist(hero_dist, bins=25, alpha=0.75, color="#3b82f6", label=f"Heroes (Win: {hero_win_rate:.1f}%)")
        ax.hist(villain_dist, bins=25, alpha=0.75, color="#ef4444", label=f"Villains (Win: {100 - hero_win_rate:.1f}%)")

        ax.axvline(avg_hero, color="#93c5fd", linestyle="--", linewidth=1.5, label=f"Hero Avg: {avg_hero:.1f}")
        ax.axvline(avg_villain, color="#fca5a5", linestyle="--", linewidth=1.5, label=f"Villain Avg: {avg_villain:.1f}")

        ax.set_title(f"14 Million Futures — Score Distribution ({iterations:,} Runs)", color="#f8fafc", fontsize=12, fontweight="bold")
        ax.set_xlabel("Final Battle Score (after ±10% luck)", color="#cbd5e1")
        ax.set_ylabel("Number of Futures", color="#cbd5e1")
        ax.tick_params(colors="#cbd5e1")
        ax.grid(axis="y", color="#334155", linestyle=":", alpha=0.6)
        ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#f8fafc", fontsize=8)

        plt.tight_layout()
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=130, facecolor=fig.get_facecolor())
        plt.close(fig)
        buf.seek(0)
        return base64.b64encode(buf.read()).decode("utf-8")