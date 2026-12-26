import json
from model import DATA_DIR, BIRIMLER, siniflandir

ETIKETLER = (*BIRIMLER, "insana_birak")
TURLER = ("normal", "kisa", "yazim_hatali", "belirsiz")

def ozet():
    return dict(toplam=0, dogru=0, yanlis=0, insana_birakilan=0)

def analiz_et():
    with (DATA_DIR / "sikayetler.json").open(encoding="utf-8") as f:
        ornekler = json.load(f)
    sonuc = {"toplam": len(ornekler), "birim_ozeti": {b: ozet() for b in ETIKETLER}, "tur_ozeti": {t: ozet() for t in TURLER}, "karisiklik_matrisi": {b: dict.fromkeys(ETIKETLER, 0) for b in ETIKETLER}, "hatalar": []}
    for ornek in ornekler:
        gercek, tur = ornek["birim"], ornek["tur"]
        r = siniflandir(ornek["metin"])
        tahmin = r["tahmin"]
        sonuc["karisiklik_matrisi"][gercek][tahmin] += 1
        for s in (sonuc["birim_ozeti"][gercek], sonuc["tur_ozeti"][tur]):
            s["toplam"] += 1
            if tahmin == gercek:
                s["dogru"] += 1
            elif tahmin != "insana_birak":
                s["yanlis"] += 1
            if tahmin == "insana_birak":
                s["insana_birakilan"] += 1
        if tahmin != gercek:
            sonuc["hatalar"].append({"id": ornek["id"], "metin": ornek["metin"], "gercek": gercek, "tahmin": tahmin, "tur": tur, "guven": r["guven"], "neden": r["neden"]})
    cikti = json.dumps(sonuc, ensure_ascii=False, indent=2)
    (DATA_DIR / "analiz_sonucu.json").write_text(cikti + "\n", encoding="utf-8")
    print(cikti)
    return sonuc

if __name__ == "__main__":
    analiz_et()
