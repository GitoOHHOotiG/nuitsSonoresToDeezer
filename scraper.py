
---

### `scraper.py` (complet)

```python
"""
Scrape le lineup de nuits-sonores.com et met à jour lineup.yml.
Les sélecteurs CSS sont à adapter si le site change son template.
"""

import re
import sys
import requests
from bs4 import BeautifulSoup
import yaml
from pathlib import Path

URL = "https://nuits-sonores.com/"
CONFIG = Path("lineup.yml")

# ─── Config dates ───────────────────────────────────────────────────────────
DAYS = {
    "mercredi": "2027-05-05",
    "jeudi":    "2027-05-06",
    "vendredi": "2027-05-07",
    "samedi":   "2027-05-08",
    "dimanche": "2027-05-09",
}

LABELS = {
    "2027-05-05": "Mercredi 5 mai",
    "2027-05-06": "Jeudi 6 mai",
    "2027-05-07": "Vendredi 7 mai",
    "2027-05-08": "Samedi 8 mai",
    "2027-05-09": "Dimanche 9 mai (Closing Day)",
}


def clean_artist_name(raw: str) -> str:
    """Nettoie un nom d'artiste : retire (live), b2b, vs, presents, etc."""
    name = raw.strip()
    # Retire les suffixes live/A/V/hybrid
    name = re.sub(r"\s*[\(（].*?[\)）]", "", name)
    # Retire "presents X", "ft. X", "with X"
    name = re.sub(r"\s+(presents|ft\.|with)\s+.+", "", name, flags=re.I)
    # Si "b2b" ou "vs" ou "&" → sépare
    parts = re.split(r"\s+(?:b2b|vs|&|and)\s+", name, flags=re.I)
    return [p.strip() for p in parts if p.strip()]


def parse_lineup(html: str) -> dict:
    """
    Parse le HTML du site et retourne {date: [artistes]}.
    ADAPTER les sélecteurs selon le DOM réel (F12 → inspect).
    """
    soup = BeautifulSoup(html, "html.parser")
    lineup = {date: [] for date in DAYS.values()}

    # ─── Stratégie 1 : sections par jour ─────────────────────────────────
    # Exemple si le site utilise <section> ou <div> avec un attribut data-day
    sections = soup.select("[data-day], .day-section, .schedule-day")
    if sections:
        for section in sections:
            day_key = section.get("data-day", "") or section.get("class", [""])[0]
            # Trouve la date correspondante
            date = None
            for key, val in DAYS.items():
                if key in day_key.lower():
                    date = val
                    break
            if date:
                # Chaque artiste dans un élément .artist, .name, etc.
                artists_raw = section.select(".artist, .artist-name, .name")
                for a in artists_raw:
                    for name in clean_artist_name(a.get_text(strip=True)):
                        if name and name not in lineup[date]:
                            lineup[date].append(name)
        return lineup

    # ─── Stratégie 2 : fallback regex sur le texte brut ─────────────────
    text = soup.get_text("\n")
    # Cherche les blocs "Mercredi 5 mai" ... "Jeudi 6 mai" etc.
    for day_key, date in DAYS.items():
        pattern = rf"{day_key.capitalize()}.*?(?=(?:(?:jeudi|vendredi|samedi|dimanche)\s|\Z))"
        match = re.search(pattern, text, re.I | re.S)
        if match:
            block = match.group(0)
            # Extrait les noms (entre · ou - ou à la ligne)
            names = re.split(r"[·\n\-]+", block)
            for n in names:
                for name in clean_artist_name(n):
                    if len(name) > 2 and name not in lineup[date]:
                        lineup[date].append(name)

    return lineup


def load_config() -> dict:
    if CONFIG.exists():
        with open(CONFIG, encoding="utf-8") as f:
            return yaml.safe_load(f)
    # Config par défaut
    return {
        "festival": "Nuits Sonores 2027",
        "days": [
            {"date": d, "label": LABELS[d], "artists": []}
            for d in sorted(DAYS.values())
        ],
    }


def save_config(config: dict):
    with open(CONFIG, "w", encoding="utf-8") as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)


def main():
    print(f"→ Fetch {URL}")
    resp = requests.get(URL, timeout=30, headers={
        "User-Agent": "Mozilla/5.0 (NuitsSonoresBot/1.0)"
    })
    resp.raise_for_status()

    lineup = parse_lineup(resp.text)

    # Vérification : si 0 artistes trouvés, probable problème de parsing
    total = sum(len(v) for v in lineup.values())
    if total == 0:
        print("⚠️  Aucun artiste trouvé — le template a peut-être changé.")
        print("   Inspecte le HTML et adapte les sélecteurs dans parse_lineup().")
        sys.exit(1)

    config = load_config()
    for day in config["days"]:
        if day["date"] in lineup:
            day["artists"] = lineup[day["date"]]

    save_config(config)
    print(f"✅ lineup.yml mis à jour — {total} artistes au total.")
    for day in config["days"]:
        print(f"   {day['label']}: {len(day['artists'])} artistes")


if __name__ == "__main__":
    main()   
