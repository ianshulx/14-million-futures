<div align="center">

<img src="static/logo.png" alt="14M Futures Emblem" width="130" />

# 14M FUTURES

### Marvel Multiverse Monte Carlo Battle Simulator & Analytics Engine

*"I went forward in time to view alternate futures. To see all the possible outcomes of the coming conflict."*

<p> <img src="https://img.shields.io/badge/Python-3.11%2B-00ff7f?style=for-the-badge&logo=python&logoColor=020805" alt="Python" /> <img src="https://img.shields.io/badge/Django-REST%20Framework-05c46b?style=for-the-badge&logo=django&logoColor=white" alt="Django DRF" /> <img src="https://img.shields.io/badge/Pandas%20%7C%20NumPy-Analytics-00ff7f?style=for-the-badge&logo=pandas&logoColor=020805" alt="Pandas" /> <img src="https://img.shields.io/badge/Matplotlib-Visuals-10b981?style=for-the-badge&logo=plotly&logoColor=white" alt="Matplotlib" /> <img src="https://img.shields.io/badge/Tailwind%20CSS-Time%20Stone%20HUD-020805?style=for-the-badge&logo=tailwindcss&logoColor=00ff7f" alt="Tailwind CSS" /> <img src="https://img.shields.io/badge/Tests-pytest%20Passing-00ff7f?style=for-the-badge&logo=pytest&logoColor=020805" alt="pytest" /> </p>

<p> <a href="#-key-features">Key Features</a> • <a href="#-multiverse-analytics">Multiverse Analytics</a> • <a href="#-quick-start">Quick Start</a> • <a href="#-api-reference">API Reference</a> • <a href="#-deployment">Deployment</a> </p>

</div>

---

## ⚡ Overview

**14M FUTURES** is a full-stack **Django + DRF + Pandas** tactical simulation platform styled after the **MCU Time Stone HUD** (obsidian dark `#020805`, neon Time Stone green `#00ff7f`, and Chaos crimson `#ff2a5f`).

It runs **500 to 10,000 Monte Carlo iterations** per battle matchup—factoring in scaled power tiers, elemental resistances/weaknesses, team leadership bonuses, rivalry betrayals, environmental modifiers, and ±10% luck variance—then logs every future to SQL for live **Multiverse Intelligence**.

---

## 🚀 Key Features

| Module | What It Does |
| :--- | :--- |
| **Random Scan (Equal 6v6)** | Randomly drafts **1–6 Heroes** vs. **1–6 Villains** under randomized Earth sector, location, prep time, and surprise conditions. |
| **Manual Draft Mode** | Real-time normalized search & roster picker (`GET /api/roster/`) allowing exact custom team building up to 6 combatants per side. |
| **Verdict Banner** | Instant Hero vs. Villain win probability, H:V win ratio, draw handling, split progress bar, and score margin. |
| **Score Distribution Waveform** | Inline headless `matplotlib` distribution chart rendered as Base64 right inside the dashboard. |
| **Combat Power Matrix** | Shared-scale mirrored horizontal bars comparing **Total Power, Strength, Speed, Intelligence, Durability, Combat Skill, and Stamina**. |
| **Unit Telemetry Tables** | Per-character stat breakdowns with amber top-performer highlights and individual team power-share bars. |
| **Sacred Timeline Archive** | Persistent SQL-backed history feed tracking every simulated future and overall Hero Win average. |

---

## 🧠 Multiverse Analytics

Powered by **Pandas**, **NumPy**, and **Matplotlib** over logged `SimulationRun` records via `GET /api/analytics/`:

<details> <summary><b>Click to expand all 5 Creative Analytics Modules</b></summary>

1. **Location × Preparation Heatmap:** `pandas.pivot_table` rendered as a dark-themed `matplotlib` heatmap showing exact Hero Win % across battle environments.
2. **Infinity Synergy Duos:** Uses `itertools.combinations` + `groupby` to rank the strongest Hero pairs by combined win rate.
3. **Threat Ranking & Chaos Index:** Ranks the deadliest Villains alongside their raw power score and win rate.
4. **Villain Alliance Drop-Off (1–6):** Measures how Hero victory chances shift as Villain squad size scales from 1 to 6.
5. **Clutch Factor & Underrated Heroes:** Detects the **Closest Call** (win rate nearest to 50%) and highlights **Delta/Beta-tier heroes** who punch above their weight class.

</details>

---

## 🏗️ Architecture Flow

```mermaid
graph LR
    A[Time Stone HUD<br/>Tailwind + JS] -->|REST API| B[Django REST Framework<br/>Pydantic Validation]
    B --> C[BattleEngine<br/>Monte Carlo + NumPy]
    B --> D[MultiverseAnalytics<br/>Pandas + Matplotlib]
    C --> E[(SQL Database<br/>Character & SimulationRun)]
    D --> E
```

---

## 📡 API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Interactive Time Stone Tactical Dashboard |
| `GET` | `/api/roster/` | Full Hero & Villain roster with stats for Manual Draft |
| `POST` | `/api/simulate/random/` | Run a random equal 6v6 Monte Carlo simulation |
| `POST` | `/api/simulate/custom/` | Run a custom drafted matchup simulation |
| `GET` | `/api/history/` | Recent simulated timelines & overall Hero Win average |
| `GET` | `/api/analytics/` | Live pandas/matplotlib Multiverse Analytics summary |

<details> <summary><b>Sample <code>POST /api/simulate/custom/</code> Payload</b></summary>

```json
{
  "heroes": ["Iron Man", "Doctor Strange", "Thor"],
  "villains": ["Thanos", "Doctor Doom", "Loki"],
  "iterations": 5000
}
```

</details>

---

## 💻 Quick Start (Local Setup)

### 1. Clone & Create Virtual Environment

```powershell
git clone https://github.com/<YOUR_USERNAME>/14-million-futures.git
cd 14-million-futures
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies & Run Migrations

```powershell
python -m pip install -r requirements.txt
python manage.py migrate
```

### 3. Seed the Marvel Roster CSV

```powershell
python manage.py <your_import_command>
```

### 4. Start the Server

```powershell
python manage.py runserver
```

Open **`http://127.0.0.1:8000/`** in your browser.

---

## 🧪 Running Tests

```powershell
python -m pytest -v
```

Covers `BattleEngine` scaling, matchup resolution, and API validation.

---

## ☁️ Deployment (Render.com)

1. Push the repository to GitHub (excluding `.venv/`, `db.sqlite3`, and `.env`).
2. Create a new **Web Service** on [Render](https://render.com) connected to your repo:
   * **Build Command:** `pip install -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput`
   * **Start Command:** `gunicorn config.wsgi:application`
3. Add environment variables: `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS=.onrender.com`.

---

## 🤝 Connect & Credits

Built with Python, Django, DRF, Pandas, NumPy, Matplotlib, Tailwind CSS, and pytest.

<p align="center"> <i>⭐ If you enjoyed exploring alternate futures, consider starring this repository!</i> </p>