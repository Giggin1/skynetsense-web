# SkyNetSense - server Flask: riceve le letture dalle stazioni e le salva su MongoDB
import os
from datetime import datetime, timezone
from flask import Flask, request, jsonify
from pymongo import MongoClient, DESCENDING

app = Flask(__name__)

client = MongoClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))
db = client["skynetsense"]          # nome del database
letture = db["letture"]             # una lettura = un documento
API_KEY = os.environ.get("API_KEY", "cambiami-123")   # la cambio nel docker-compose.yml

letture.create_index([("stazione", 1), ("ts", DESCENDING)])  # rende veloci le ricerche per stazione e data


@app.route("/")
def home():
    return "SkyNetSense server attivo"   # pagina provvisoria, poi qui va il sito


@app.route("/api/letture", methods=["POST"])
def nuova_lettura():
    if request.headers.get("X-API-Key") != API_KEY:   # chi non ha la chiave non scrive
        return jsonify(errore="chiave API non valida"), 401

    dati = request.get_json(silent=True)
    if not dati or "stazione" not in dati or "valori" not in dati:
        return jsonify(errore="servono 'stazione' e 'valori'"), 400

    doc = {
        "stazione": dati["stazione"],                # es. "esterno-01", "interno-01"
        "ts": datetime.now(timezone.utc),            # l'ora la metto io, l'ESP32 non ce l'ha
        "valori": dati["valori"],                    # dizionario libero: ogni stazione manda i sensori che ha
    }
    letture.insert_one(doc)
    print("Ricevuto:", doc["stazione"], doc["valori"], flush=True)   # lo vedo con docker compose logs -f app
    return jsonify(ok=True), 201


@app.route("/api/letture", methods=["GET"])
def ultime_letture():
    # es. /api/letture?stazione=esterno-01&limite=20
    filtro = {}
    if request.args.get("stazione"):
        filtro["stazione"] = request.args["stazione"]
    limite = int(request.args.get("limite", 50))    # quante letture restituire al massimo

    risultato = []
    for d in letture.find(filtro).sort("ts", DESCENDING).limit(limite):
        risultato.append({
            "stazione": d["stazione"],
            "ts": d["ts"].isoformat(),
            "valori": d["valori"],
        })
    return jsonify(risultato)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)   # 5001 perché sul Mac la 5000 è di AirPlay