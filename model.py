import json
import re
from collections import Counter
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
BIRIMLER = ("su", "yol", "temizlik", "ulasim", "park")
GUVEN_ESIGI = 0.50
FARK_ESIGI = 0.15
YAKLASIK_ESIK = 0.83

def temizle(metin):
    metin = metin.replace("İ", "i").replace("I", "ı").lower()
    return " ".join(re.findall(r"[a-z0-9]+", metin.translate(str.maketrans("çğıöşü", "cgiosu"))))

def benzerlik(a, b):
    if a == b:
        return 1.0
    if min(len(a), len(b)) <= 3:
        return 0.0
    kisa, uzun = sorted((a, b), key=len)
    if len(kisa) >= 4 and uzun.startswith(kisa) and len(kisa)/len(uzun) >= 0.55:
        return 0.90
    if len(kisa) >= 5 and kisa[:5] == uzun[:5] and len(kisa)/len(uzun) >= 0.55:
        return 0.87
    if len(kisa) >= 5 and len(uzun)-len(kisa) <= 3:
        oran = SequenceMatcher(None, a, b).ratio()
        if oran >= YAKLASIK_ESIK:
            return 0.75 + 0.2*oran
    return 0.0

@lru_cache(maxsize=1)
def _sozluk_yukle(dosya, mtime_ns, boyut):
    with dosya.open(encoding="utf-8") as f:
        ham = json.load(f)
    if not isinstance(ham, dict):
        raise ValueError("sozluk.json bir nesne olmalıdır.")
    sozluk = {}
    for b in BIRIMLER:
        ifadeler = ham.get(b, [])
        if not isinstance(ifadeler, list) or not all(isinstance(i, str) for i in ifadeler):
            raise ValueError(f"{b} sözlüğü metinlerden oluşan bir liste olmalıdır.")
        sozluk[b] = frozenset(k for ifade in ifadeler for k in temizle(ifade).split())
    return sozluk

def sozluk_yukle():
    dosya = DATA_DIR / "sozluk.json"
    bilgi = dosya.stat()
    return _sozluk_yukle(dosya, bilgi.st_mtime_ns, bilgi.st_size)

def siniflandir(metin):
    if not isinstance(metin, str):
        raise ValueError("metin bir yazı olmalıdır.")
    sozluk = sozluk_yukle()
    kelimeler = Counter(temizle(metin).split())
    adaylar = dict.fromkeys(BIRIMLER, 0)
    puanlar = dict.fromkeys(BIRIMLER, 0.0)
    eslesen = []
    for kelime, adet in kelimeler.items():
        bulundu = False
        for b in BIRIMLER:
            puan = max((benzerlik(kelime, hedef) for hedef in sozluk[b]), default=0)
            if puan:
                adaylar[b] += adet
                puanlar[b] += puan*adet
                bulundu = True
        if bulundu:
            eslesen.append(kelime)
    birinci, ikinci = sorted(BIRIMLER, key=lambda b: -puanlar[b])[:2]
    toplam = sum(puanlar.values())
    tahmin = "insana_birak"
    guven = 0.0
    if not toplam:
        neden = "Hiçbir birimle eşleşen kelime bulunamadı."
    else:
        guven = round(min(1.0, 0.55*puanlar[birinci]/toplam + 0.25*puanlar[birinci]/adaylar[birinci] + 0.20*len(eslesen)/len(kelimeler)), 2)
        if (puanlar[birinci]-puanlar[ikinci])/toplam < FARK_ESIGI:
            neden = "En yüksek iki birimin puanları eşit veya birbirine çok yakın."
        elif guven < GUVEN_ESIGI:
            neden = "Güven skoru eşik altında."
        else:
            tahmin = birinci
            neden = f"En yüksek skor {birinci} biriminde toplandı."
    return {"metin": metin, "tahmin": tahmin, "insana_birak": tahmin == "insana_birak", "guven": guven, "eslesen_kelimeler": eslesen, "adaylar": adaylar, "neden": neden}
