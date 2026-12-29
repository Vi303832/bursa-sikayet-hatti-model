import json
import os
import re
import threading
import time
from collections import deque
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix

from model import DATA_DIR, siniflandir

STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_METIN_UZUNLUGU = 2000
HIZ_PENCERE_SN = 60
SINIFLANDIR_LIMIT = 30
GENEL_API_LIMIT = 120
MAX_HIZ_ANAHTARI = 10000

TCKN_RE = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")
TELEFON_RE = re.compile(r"(?<!\d)(?:\+?90[\s.-]?)?0?[\s.-]?5\d{2}[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}(?!\d)")

VARSAYILAN_ORIGINLER = [
    "https://bursasikayet.xdeapp.com",
    "http://127.0.0.1:5000",
    "http://localhost:5000",
    "http://127.0.0.1:8765",
    "http://localhost:8765",
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://localhost:3000",
]

_ortam_origin = os.environ.get("ALLOWED_ORIGINS", "").strip()
IZINLI_ORIGINLER = [o.strip() for o in _ortam_origin.split(",") if o.strip()] if _ortam_origin else VARSAYILAN_ORIGINLER

if STATIC_DIR.is_dir():
    app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="")
else:
    app = Flask(__name__, static_folder=None)

app.config["MAX_CONTENT_LENGTH"] = 32 * 1024
# İletilen başlıklara ancak güvenilir bir reverse proxy varsa güven.
proxy_sayisi = int(os.environ.get("TRUSTED_PROXY_HOPS", "0"))
if proxy_sayisi < 0:
    raise ValueError("TRUSTED_PROXY_HOPS negatif olamaz.")
if proxy_sayisi:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=proxy_sayisi, x_proto=proxy_sayisi)

CORS(
    app,
    resources={r"/api/*": {"origins": IZINLI_ORIGINLER}},
    methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

_istek_gecmisi = {}
_hiz_kilidi = threading.Lock()


def kisisel_veri_iceriyor_mu(metin):
    return bool(TCKN_RE.search(metin) or TELEFON_RE.search(metin))


def _hiz_siniri_kontrol(anahtar, limit):
    simdi = time.monotonic()
    sinir_zamani = simdi - HIZ_PENCERE_SN
    with _hiz_kilidi:
        if len(_istek_gecmisi) > 1000 and anahtar not in _istek_gecmisi:
            silinecek = [k for k, v in _istek_gecmisi.items() if not v or v[-1] <= sinir_zamani]
            for k in silinecek:
                del _istek_gecmisi[k]
        if anahtar not in _istek_gecmisi and len(_istek_gecmisi) >= MAX_HIZ_ANAHTARI:
            return False, HIZ_PENCERE_SN
        kayitlar = _istek_gecmisi.setdefault(anahtar, deque())
        while kayitlar and kayitlar[0] <= sinir_zamani:
            kayitlar.popleft()
        if len(kayitlar) >= limit:
            kalan = max(1, int(HIZ_PENCERE_SN - (simdi - kayitlar[0])) + 1)
            return False, kalan
        kayitlar.append(simdi)
        return True, 0


@app.before_request
def api_hiz_siniri():
    if request.method == "OPTIONS" or not request.path.startswith("/api/"):
        return None
    ip = request.remote_addr or "bilinmiyor"
    if request.path == "/api/siniflandir":
        izinli, kalan = _hiz_siniri_kontrol(("siniflandir", ip), SINIFLANDIR_LIMIT)
    else:
        izinli, kalan = _hiz_siniri_kontrol(("genel", ip), GENEL_API_LIMIT)
    if not izinli:
        yanit = jsonify({"hata": "Çok fazla istek gönderdiniz. Lütfen biraz bekleyip tekrar deneyin."})
        yanit.status_code = 429
        yanit.headers["Retry-After"] = str(kalan)
        return yanit
    return None


@app.after_request
def guvenlik_basliklari(yanit):
    yanit.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self'; "
        "style-src-attr 'unsafe-inline'; "
        "font-src 'self'; "
        "img-src 'self' data:; "
        "connect-src 'self'; "
        "object-src 'none'; "
        "base-uri 'none'; "
        "frame-ancestors 'self'"
    )
    yanit.headers["X-Content-Type-Options"] = "nosniff"
    yanit.headers["X-Frame-Options"] = "SAMEORIGIN"
    yanit.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    yanit.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.is_secure:
        yanit.headers["Strict-Transport-Security"] = "max-age=31536000"
    if request.path.startswith("/api/"):
        yanit.headers["Cache-Control"] = "no-store"
    return yanit


@app.errorhandler(413)
def govde_cok_buyuk(_hata):
    return jsonify({"hata": "Gönderilen istek boyutu izin verilen sınırı aşıyor."}), 413


@app.get("/")
def anasayfa():
    if (STATIC_DIR / "index.html").is_file():
        return app.send_static_file("index.html")
    return jsonify({"durum": "ok", "mesaj": "Bursa Belediyesi Şikâyet Hattı API çalışıyor."})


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
    metin = govde["metin"]
    if len(metin) > MAX_METIN_UZUNLUGU:
        return jsonify({"hata": f"Şikâyet metni en fazla {MAX_METIN_UZUNLUGU} karakter olabilir."}), 400
    if kisisel_veri_iceriyor_mu(metin):
        return jsonify({
            "hata": "Metinde T.C. kimlik numarası veya cep telefonu numarası paylaşılmamalıdır. Lütfen kişisel verileri çıkarıp tekrar deneyin."
        }), 400
    try:
        return jsonify(siniflandir(metin))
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
