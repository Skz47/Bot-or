"""Alertes XAUUSD vers Telegram (cassure en bougies 1 h). Pour s'entraîner en démo."""
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

PERIODE = 20  # nombre de bougies qui définissent le support et la résistance


def lire_json(url, donnees=None):
    corps = urllib.parse.urlencode(donnees).encode() if donnees else None
    with urllib.request.urlopen(url, data=corps, timeout=30) as reponse:
        return json.load(reponse)


def envoyer(texte):
    url = f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/sendMessage"
    lire_json(url, {"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": texte})


def bougies():
    params = urllib.parse.urlencode({
        "symbol": "XAU/USD", "interval": "1h", "outputsize": 60,
        "timezone": "UTC", "apikey": os.environ["TWELVE_API_KEY"],
    })
    data = lire_json("https://api.twelvedata.com/time_series?" + params)
    if "values" not in data:
        raise SystemExit(f"Erreur Twelve Data : {data.get('message', data)}")
    maintenant = datetime.now(timezone.utc)
    fermees = []
    for v in reversed(data["values"]):  # de la plus ancienne à la plus récente
        debut = datetime.fromisoformat(v["datetime"]).replace(tzinfo=timezone.utc)
        fin = debut + timedelta(hours=1)
        if fin <= maintenant:
            fermees.append({"fin": fin, "h": float(v["high"]),
                            "l": float(v["low"]), "c": float(v["close"])})
    return fermees


def analyser(b):
    """Renvoie un message si la dernière bougie fermée casse la zone, sinon None."""
    derniere, avant = b[-1], b[-2]
    zone = b[-PERIODE - 1:-1]
    resistance = max(x["h"] for x in zone)
    support = min(x["l"] for x in zone)
    # ATR : amplitude moyenne des 14 dernières bougies, pour placer le stop
    atr = sum(max(x["h"], p["c"]) - min(x["l"], p["c"])
              for p, x in zip(b[-15:-1], b[-14:])) / 14

    if derniere["c"] > resistance and avant["c"] <= resistance:
        sens, signe, niveau = "ACHAT", 1, resistance
    elif derniere["c"] < support and avant["c"] >= support:
        sens, signe, niveau = "VENTE", -1, support
    else:
        return None

    entree = derniere["c"]
    stop = entree - signe * 1.5 * atr
    objectif = entree + signe * 3 * atr
    return (f"XAUUSD : signal {sens} (DÉMO)\n"
            f"Cassure du niveau {niveau:.2f}\n"
            f"Entrée : {entree:.2f}\n"
            f"Stop loss : {stop:.2f}\n"
            f"Take profit : {objectif:.2f}\n"
            "Vérifie le prix sur MT5 et les annonces avant d'agir. Aucun gain garanti.")


def main():
    b = bougies()
    if os.environ.get("TEST") == "true":
        envoyer(f"Test réussi. Dernier prix fermé de l'or : {b[-1]['c']:.2f}")
        return
    # Marché fermé ou données anciennes : pas d'alerte
    if datetime.now(timezone.utc) - b[-1]["fin"] >= timedelta(hours=1):
        return
    message = analyser(b)
    if message:
        envoyer(message)


if __name__ == "__main__":
    main()
