# Bursa Belediyesi Şikâyet Hattı — Model & API

Python + Flask, sözlük tabanlı Bag-of-Words sınıflandırıcı. Ağır ML bağımlılığı yok.

## Kurulum
```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python test_hata_analizi.py
python app.py
```
Üretim (Linux): `gunicorn app:app`.

## API
- GET /api/saglik
- POST /api/siniflandir — JSON: {"metin":"çöpler toplanmıyo koku var"}; boş/geçersiz metin 400.
- GET /api/analiz — analiz_sonucu.json, yoksa 404.
- GET /api/ornekler — sikayetler.json, yoksa 404.

## Eşikler
Güven: 0.50; normalize edilmiş birinci-ikinci puan farkı: 0.15; SequenceMatcher: 0.83 (en az 5 harf). 2–3 harfli kelimeler yalnızca tam eşleşir. Uzun sözcüklerde ön-ek eşleşmesi desteklenir. Güven sezgisel skordur, kalibre edilmiş olasılık değildir. Adaylar eşleşen kelime sayılarıdır.

## Veri ve analiz
data/sikayetler.json ve data/sozluk.json geçici örneklerdir; gerçek verilerle değiştirip analiz betiğini tekrar çalıştırın. Birimler: su, yol, temizlik, ulasim, park, insana_birak. Türler: normal, kisa, yazim_hatali, belirsiz.

Analizde dogru beklenen etikete eşleşmeleri, yanlis yanlış otomatik yönlendirmeleri, insana_birakilan tüm manuel yönlendirmeleri sayar. Doğru manuel yönlendirme iki sayaçta da yer alabilir. Hatalar beklenen etiketten farklı tahminleri içerir.
