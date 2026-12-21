# 🎶 Nuits Sonores → Spotify / Deezer Playlists

Automatisation qui génère une playlist par jour du festival
[Nuits Sonores](https://nuits-sonores.com) (05–09 mai 2027, Lyon),
en récupérant les 5 dernières sorties de chaque artiste programmé.

## Architecture
cron (GitHub Actions, quotidien)
→ scrape nuits-sonores.com
→ met à jour lineup.yml
→ commit auto
→ (cascade) crée/met à jour les playlists

## Prérequis

- Python ≥ 3.10
- Un compte [Spotify Developer](https://developer.spotify.com/dashboard)
  (app gratuite, scope `playlist-modify-private`)
- *(Optionnel)* Un token Deezer si tu as une app pré-2025

## Installation

```bash
git clone https://github.com/GitoOHHOotiG/nuitsSonoresToDeezer.git
cd nuitsSonoresToDeezer
pip install -r requirements.txt
cp .env.example .env   # puis édite avec tes tokens   

## Utilisation
# Scrape le lineup (local)
python scraper.py

# Créer les playlists Spotify (local)
python create_playlists.py --target spotify

# *(Si tu as un token Deezer pré-2025)*
python create_playlists.py --target deezer   
