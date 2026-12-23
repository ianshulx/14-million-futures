import base64
import io
from itertools import combinations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from roster.models import Character
from simulator.models import SimulationRun
from simulator.services.engine import BattleEngine


def _fig_to_base64(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight", facecolor="#040f0a")
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")


class MultiverseAnalytics:
    @staticmethod
    def _load_runs_df() -> pd.DataFrame:
        runs = list(
            SimulationRun.objects.values(
                "id",
                "heroes",
                "villains",
                "conditions",
                "hero_win_rate",
                "villain_win_rate",
                "avg_hero_score",
                "avg_villain_score",
            )
        )
        if not runs:
            return pd.DataFrame()
        df = pd.DataFrame(runs)
        df["n_heroes"] = df["heroes"].apply(len)
        df["n_villains"] = df["villains"].apply(len)
        df["location"] = df["conditions"].apply(
            lambda c: (c or {}).get("location", "City")
        )
        df["preparation"] = df["conditions"].apply(
            lambda c: (c or {}).get("preparation", "None")
        )
        return df

    @classmethod
    def get_summary(cls) -> dict:
        df = cls._load_runs_df()
        if df.empty:
            return {
                "total_runs": 0,
                "villain_dropoff": [],
                "threat_ranking": [],
                "underrated_heroes": [],
                "synergy_duos": [],
                "chaos_index": [],
                "clutch_moments": {"closest_call": None, "top_upsets": []},
                "heatmap_base64": None,
            }

        # 1. Villain Alliance Size Drop-off (1 to 6)
        dropoff_df = (
            df.groupby("n_villains")["hero_win_rate"]
            .agg(runs="count", avg_hero_win_rate="mean")
            .reset_index()
            .sort_values("n_villains")
        )
        villain_dropoff = [
            {
                "villain_count": int(r["n_villains"]),
                "runs": int(r["runs"]),
                "avg_hero_win_rate": round(float(r["avg_hero_win_rate"]), 1),
            }
            for _, r in dropoff_df.iterrows()
        ]

        # 2. Threat Ranking (Hardest villains to beat)
        v_df = df[["villains", "hero_win_rate"]].explode("villains")
        threat_df = (
            v_df.groupby("villains")["hero_win_rate"]
            .agg(appearances="count", avg_hero_win_rate="mean")
            .reset_index()
            .sort_values(["avg_hero_win_rate", "appearances"], ascending=[True, False])
            .head(10)
        )
        threat_ranking = [
            {
                "villain": str(r["villains"]),
                "appearances": int(r["appearances"]),
                "avg_hero_win_rate": round(float(r["avg_hero_win_rate"]), 1),
            }
            for _, r in threat_df.iterrows()
        ]

        # 3. Underrated Heroes (Delta/Beta tier)
        low_tier_map = dict(
            Character.objects.filter(
                side=Character.Side.HERO, level__in=["Delta", "Beta"]
            ).values_list("name", "power")
        )
        h_df = df[["heroes", "hero_win_rate"]].explode("heroes")
        h_df = h_df[h_df["heroes"].isin(low_tier_map.keys())]
        underrated_heroes = []
        if not h_df.empty:
            u_df = (
                h_df.groupby("heroes")["hero_win_rate"]
                .agg(appearances="count", avg_hero_win_rate="mean")
                .reset_index()
                .sort_values(["avg_hero_win_rate", "appearances"], ascending=[False, False])
                .head(10)
            )
            underrated_heroes = [
                {
                    "hero": str(r["heroes"]),
                    "power": int(low_tier_map[r["heroes"]]),
                    "appearances": int(r["appearances"]),
                    "avg_hero_win_rate": round(float(r["avg_hero_win_rate"]), 1),
                }
                for _, r in u_df.iterrows()
            ]

        # 4. Infinity Synergy Matrix (Best Hero Duos)
        duo_records = []
        for _, row in df.iterrows():
            heroes = sorted(set(row["heroes"]))
            for pair in combinations(heroes, 2):
                duo_records.append(
                    {"duo": f"{pair[0]} + {pair[1]}", "hero_win_rate": row["hero_win_rate"]}
                )
        synergy_duos = []
        if duo_records:
            duo_df = (
                pd.DataFrame(duo_records)
                .groupby("duo")["hero_win_rate"]
                .agg(matches="count", avg_hero_win_rate="mean")
                .reset_index()
                .sort_values(["avg_hero_win_rate", "matches"], ascending=[False, False])
                .head(8)
            )
            synergy_duos = [
                {
                    "duo": str(r["duo"]),
                    "matches": int(r["matches"]),
                    "avg_hero_win_rate": round(float(r["avg_hero_win_rate"]), 1),
                }
                for _, r in duo_df.iterrows()
            ]

        # 5. Chaos Index (Villain Power vs Villain Win Rate)
        villain_power_map = dict(
            Character.objects.filter(side=Character.Side.VILLAIN).values_list("name", "power")
        )
        chaos_index = [
            {
                "villain": str(r["villains"]),
                "power": int(villain_power_map.get(r["villains"], 0)),
                "appearances": int(r["appearances"]),
                "villain_win_rate": round(100.0 - float(r["avg_hero_win_rate"]), 1),
            }
            for _, r in threat_df.iterrows()
        ]

        # 6. Clutch Factor & Closest Calls
        df["closeness"] = (df["hero_win_rate"] - 50.0).abs()
        closest = df.sort_values("closeness").iloc[0]
        closest_call = {
            "id": int(closest["id"]),
            "heroes": closest["heroes"],
            "villains": closest["villains"],
            "hero_win_rate": round(float(closest["hero_win_rate"]), 1),
            "location": str(closest["location"]),
        }

        upset_df = df[(df["hero_win_rate"] >= 40) & (df["hero_win_rate"] <= 60)].head(5)
        top_upsets = [
            {
                "id": int(r["id"]),
                "heroes": r["heroes"],
                "villains": r["villains"],
                "hero_win_rate": round(float(r["hero_win_rate"]), 1),
                "location": str(r["location"]),
            }
            for _, r in upset_df.iterrows()
        ]

        # 7. Environmental Heatmap (Location x Preparation)
        pivot = df.pivot_table(
            index="location",
            columns="preparation",
            values="hero_win_rate",
            aggfunc="mean",
        )
        heatmap_b64 = None
        if not pivot.empty:
            fig, ax = plt.subplots(figsize=(6.2, 3.6))
            fig.patch.set_facecolor("#040f0a")
            ax.set_facecolor("#040f0a")
            im = ax.imshow(pivot.fillna(50).values, cmap="RdYlGn", vmin=0, vmax=100, aspect="auto")

            ax.set_xticks(np.arange(len(pivot.columns)))
            ax.set_yticks(np.arange(len(pivot.index)))
            ax.set_xticklabels(pivot.columns, color="#a7f3d0", fontsize=8, rotation=20, ha="right")
            ax.set_yticklabels(pivot.index, color="#a7f3d0", fontsize=8)
            ax.set_title("Hero Win % by Location × Preparation", color="#00ff7f", fontsize=10, pad=10)

            for i in range(len(pivot.index)):
                for j in range(len(pivot.columns)):
                    val = pivot.iloc[i, j]
                    label = f"{val:.0f}%" if pd.notna(val) else "—"
                    ax.text(j, i, label, ha="center", va="center", color="#020805", fontsize=8, fontweight="bold")

            cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
            cbar.ax.tick_params(colors="#a7f3d0", labelsize=7)
            heatmap_b64 = _fig_to_base64(fig)

        return {
            "total_runs": int(len(df)),
            "villain_dropoff": villain_dropoff,
            "threat_ranking": threat_ranking,
            "underrated_heroes": underrated_heroes,
            "synergy_duos": synergy_duos,
            "chaos_index": chaos_index,
            "clutch_moments": {"closest_call": closest_call, "top_upsets": top_upsets},
            "heatmap_base64": heatmap_b64,
        }

    @staticmethod
    def sensitivity_sweep(heroes, villains, iterations: int = 500) -> list[dict]:
        """Tests the same matchup across multiple locations to show win-rate swing."""
        locations = ["City", "Space", "Wakanda", "Desert", "Quantum Realm"]
        results = []
        for loc in locations:
            sim = BattleEngine.simulate(heroes, villains, {"location": loc}, iterations=iterations)
            results.append(
                {
                    "location": loc,
                    "hero_win_rate": round(float(sim["hero_win_rate"]), 1),
                    "villain_win_rate": round(float(sim["villain_win_rate"]), 1),
                }
            )
        return results
