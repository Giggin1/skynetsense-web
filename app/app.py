# SkyNetSense - server Flask: riceve le letture dalle stazioni e serve le pagine web
from datetime import datetime, timezone
from flask import Flask, request, jsonify, render_template
from pymongo import MongoClient, DESCENDING

app = Flask(__name__)

client = MongoClient("mongodb://localhost:27017", tz_aware=True)   # tz_aware: le date tornano in UTC con il fuso
db = client["skynetsense"]       # nome del database
letture = db["letture"]          # un documento = una lettura
stazioni = db["stazioni"]        # un documento = una stazione (nome, posizione, tipo)
API_KEY = "cambiami-123"         # deve essere uguale ad API_KEY nello sketch ESP32

letture.create_index([("stazione", 1), ("ts", DESCENDING)])   # rende veloci le ricerche per stazione e data


# ---------- pagine ----------

@app.route("/")
def home():
    return render_template("index.html")   # pagina della mappa (templates/index.html)


# ---------- API: stazioni ----------

@app.route("/api/stazioni", methods=["GET", "POST", "DELETE"])
def api_stazioni():
    # stessa route, comportamento diverso in base al metodo HTTP
    if request.method == "GET":
        lista = []
        for s in stazioni.find():
            ultima = letture.find_one({"stazione": s["_id"]}, sort=[("ts", DESCENDING)])   # ultima lettura di questa stazione
            lista.append({
                "id": s["_id"],
                "nome": s["nome"],
                "lat": s["lat"],
                "lon": s["lon"],
                "tipo": s["tipo"],    # "esterno" o "interno"
                "ultima": {"ts": ultima["ts"].isoformat(), "valori": ultima["valori"]} if ultima else None,
            })
        return jsonify(lista)

    if request.method == "POST":
        dati = request.get_json(silent=True) or request.form    # accetta sia JSON sia un form HTML
        try:
            stazione = {
                "_id": dati["id"].strip(),           # es. "esterno-01", lo stesso nome usato nello sketch ESP32
                "nome": dati["nome"].strip(),
                "lat": float(dati["lat"]),
                "lon": float(dati["lon"]),
                "tipo": dati.get("tipo", "esterno"),
            }
        except (KeyError, ValueError, AttributeError):
            return jsonify(errore="servono id, nome, lat e lon (numeri)"), 400
        if not stazione["_id"] or not stazione["nome"]:
            return jsonify(errore="id e nome non possono essere vuoti"), 400
        if stazioni.find_one({"_id": stazione["_id"]}):
            return jsonify(errore="esiste già una stazione con questo id"), 409
        stazioni.insert_one(stazione)
        return jsonify(ok=True), 201

    # DELETE /api/stazioni?id=esterno-01
    risultato = stazioni.delete_one({"_id": request.args.get("id")})
    if risultato.deleted_count == 0:
        return jsonify(errore="stazione non trovata"), 404
    return jsonify(ok=True)


# ---------- API: letture ----------

@app.route("/api/letture", methods=["POST"])
def nuova_lettura():
    if request.headers.get("X-API-Key") != API_KEY:   # chi non ha la chiave non scrive
        return jsonify(errore="chiave API non valida"), 401

    dati = request.get_json(silent=True)
    if not dati or "stazione" not in dati or "valori" not in dati:
        return jsonify(errore="servono 'stazione' e 'valori'"), 400

    letture.insert_one({
        "stazione": dati["stazione"],                # es. "esterno-01"
        "ts": datetime.now(timezone.utc),            # l'ora la metto io, l'ESP32 non ce l'ha
        "valori": dati["valori"],                    # dizionario libero: ogni stazione manda i sensori che ha
    })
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
        risultato.append({"stazione": d["stazione"], "ts": d["ts"].isoformat(), "valori": d["valori"]})
    return jsonify(risultato)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)   # 5001 perché sul Mac la 5000 è di AirPlay
