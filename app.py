import json
from flask import Flask, jsonify, request
from flask_cors import CORS
from model import DATA_DIR, siniflandir

app = Flask(__name__)
CORS(app)

def json_dosyasi(ad, hata):
    try:
        with (DATA_DIR / ad).open(encoding="utf-8") as f:
            return jsonify(json.load(f))
    except FileNotFoundError:
        return jsonify({"hata": hata}), 404
    except (OSError, ValueError):
        return jsonify({"hata": "Veri dosyası okunamadı."}), 500

@app.get("/api/saglik")
def saglik():
    return jsonify({"durum": "ok"})

@app.post("/api/siniflandir")
def siniflandir_api():
    govde = request.get_json(silent=True)
    if not isinstance(govde, dict) or not isinstance(govde.get("metin"), str) or not govde["metin"].strip():
        return jsonify({"hata": "Geçerli ve boş olmayan bir metin gönderilmelidir."}), 400
    try:
        return jsonify(siniflandir(govde["metin"]))
    except (OSError, ValueError, TypeError, AttributeError):
        return jsonify({"hata": "Sınıflandırma sözlüğü okunamadı."}), 500

@app.get("/api/analiz")
def analiz():
    return json_dosyasi("analiz_sonucu.json", "Analiz dosyası henüz oluşturulmadı.")

@app.get("/api/ornekler")
def ornekler():
    return json_dosyasi("sikayetler.json", "Veri seti bulunamadı.")

if __name__ == "__main__":
    app.run(port=5000)
