"""
Génère un Spotify access token via le flow "Authorization Code with PKCE".
À exécuter manuellement une fois, puis stocker le token dans .env
ou dans les GitHub Secrets.
"""

import secrets
import base64
import hashlib
import webbrowser
import requests
from urllib.parse import urlencode

CLIENT_ID = "TON_CLIENT_ID"  # ← remplace
REDIRECT_URI = "http://localhost:8888/callback"
SCOPES = "playlist-modify-private playlist-read-private"

def sha256(s: str) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(s.encode()).digest()).rstrip(b"=").decode()

def main():
    verifier = secrets.token_urlsafe(64)
    challenge = sha256(verifier)

    auth_url = "https://accounts.spotify.com/authorize?" + urlencode({
        "client_id": CLIENT_ID,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "code_challenge_method": "S256",
        "code_challenge": challenge,
    })

    print("→ Ouvre ce lien dans ton navigateur :")
    print(auth_url)
    webbrowser.open(auth_url)

    print("\n→ Après autorisation, copie le code depuis l'URL de redirection")
    code = input("Collez le code: ").strip()

    r = requests.post("https://accounts.spotify.com/api/token", data={
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": REDIRECT_URI,
        "client_id": CLIENT_ID,
        "code_verifier": verifier,
    })
    r.raise_for_status()
    token = r.json()["access_token"]
    print(f"\n✅ Token: {token}")
    print("\n→ Ajoute dans .env :  SPOTIFY_TOKEN=" + token)
    print("→ Et dans GitHub Secrets : SPOTIFY_TOKEN")

if __name__ == "__main__":
    main()   
