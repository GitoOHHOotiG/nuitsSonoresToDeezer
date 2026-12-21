"""
Crée/mets à jour les playlists Spotify (ou Deezer si token dispo).
Lit lineup.yml, cherche les 5 derniers titres par artiste via l'API publique.
"""

import os
import sys
import time
import requests
import yaml
from pathlib import Path

CONFIG = Path("lineup.yml")
TRACKS_PER_ARTIST = 5

# ─── Spotify ────────────────────────────────────────────────────────────────
SPOTIFY_BASE = "https://api.spotify.com/v1"
SPOTIFY_TOKEN = os.environ.get("SPOTIFY_TOKEN", "")

# ─── Deezer (optionnel, API publique sans token pour la recherche) ─────────
DEEZER_BASE = "https://api.deezer.com"
DEEZER_TOKEN = os.environ.get("DEEZER_TOKEN", "")


def spotify_headers():
    return {"Authorization": f"Bearer {SPOTIFY_TOKEN}"}


def search_spotify_tracks(query: str, limit: int = 5) -> list:
    """Retourne les track_ids Spotify des `limit` derniers titres de l'artiste."""
    r = requests.get(
        f"{SPOTIFY_BASE}/search",
        headers=spotify_headers(),
        params={"q": f"artist:{query}", "type": "track", "limit": limit},
        timeout=10,
    )
    r.raise_for_status()
    return [t["id"] for t in r.json().get("tracks", {}).get("items", [])]


def create_spotify_playlist(name: str) -> str:
    r = requests.post(
        f"{SPOTIFY_BASE}/me/playlists",
        headers=spotify_headers(),
        json={"name": name, "description": "Générée auto — Nuits Sonores 2027"},
        timeout=10,
    )
    r.raise_for_status()
    return r.json()["id"]


def add_to_spotify_playlist(playlist_id: str, track_ids: list):
    if not track_ids:
        return
    # Spotify accepte max 100 IDs par appel
    for i in range(0, len(track_ids), 100):
        chunk = track_ids[i:i+100]
        r = requests.post(
            f"{SPOTIFY_BASE}/playlists/{playlist_id}/tracks",
            headers=spotify_headers(),
            json={"uris": [f"spotify:track:{tid}" for tid in chunk]},
            timeout=10,
        )
        r.raise_for_status()
        time.sleep(0.2)  # rate limit


def search_deezer_tracks(artist: str, limit: int = 5) -> list:
    """Utilise l'API publique Deezer (pas de token requis pour la recherche)."""
    # 1. Trouver l'ID artiste
    r = requests.get(
        f"{DEEZER_BASE}/search",
        params={"q": artist, "type": "artist", "limit": 1},
        timeout=10,
    )
    r.raise_for_status()
    artists = r.json().get("data", [])
    if not artists:
        return []
    artist_id = artists[0]["id"]

    # 2. Récupérer les albums récents
    r = requests.get(
        f"{DEEZER_BASE}/artist/{artist_id}/top",
        params={"limit": limit},
        timeout=10,
    )
    r.raise_for_status()
    return [t["id"] for t in r.json().get("data", [])]


def deezer_export_links(artists: list, day_label: str) -> str:
    """Génère des liens Deezer (export manuel si pas de token)."""
    lines = [f"# Nuits Sonores 2027 — {day_label}\n"]
    for artist in artists:
        tracks = search_deezer_tracks(artist, TRACKS_PER_ARTIST)
        lines.append(f"\n## {artist}")
        for tid in tracks:
            lines.append(f"  https://www.deezer.com/track/{tid}")
    return "\n".join(lines)


def main():
    target = sys.argv[sys.argv.index("--target") + 1] if "--target" in sys.argv else "spotify"

    with open(CONFIG, encoding="utf-8") as f:
        config = yaml.safe_load(f)

    for day in config["days"]:
        date = day["date"]
        label = day["label"]
        artists = day["artists"]
        if not artists:
            continue

        print(f"\n{'='*50}")
        print(f"📅 {label} — {len(artists)} artistes")
        print(f"{'='*50}")

        if target == "spotify":
            if not SPOTIFY_TOKEN:
                print("❌ SPOTIFY_TOKEN manquant. Voir spotify_auth.py")
                sys.exit(1)

            pl_name = f"NS27 — {label}"
            print(f"  → Crée playlist: {pl_name}")
            pl_id = create_spotify_playlist(pl_name)

            track_ids = []
            for artist in artists:
                ids = search_spotify_tracks(artist, TRACKS_PER_ARTIST)
                print(f"    {artist}: {len(ids)} titres")
                track_ids.extend(ids)
                time.sleep(0.15)  # rate limit Spotify (50 req/min)

            add_to_spotify_playlist(pl_id, track_ids)
            print(f"  ✅ Playlist créée: {len(track_ids)} titres")
            print(f"     https://open.spotify.com/playlist/{pl_id}")

        elif target == "deezer":
            if DEEZER_TOKEN:
                # Avec token : création via API (app pré-2025 requise)
                print("  → Mode Deezer avec token (à implémenter)")
            else:
                # Sans token : export liens
                output = deezer_export_links(artists, label)
                out_file = Path(f"export_{date}.txt")
                out_file.write_text(output, encoding="utf-8")
                print(f"  📄 Export: {out_file} (import manuel sur Deezer)")

        else:
            print(f"❌ Target inconnu: {target}")
            sys.exit(1)


if __name__ == "__main__":
    main()   
