# Bursa Belediyesi Şikâyet Hattı — Model & API

- **Ana Birleştirme Deposu:** [Cinofi/bursa-sikayet-hatti](https://github.com/Cinofi/bursa-sikayet-hatti)
- **Canlı Uygulama:** [https://bursasikayet.xdeapp.com](https://bursasikayet.xdeapp.com)
- **Rol:** Model & API — Mehmet Akif Tanyeri

Python + Flask tabanlı, Türkçe normalizasyonlu ve sözlük tabanlı Bag-of-Words şikâyet sınıflandırıcısı. Ağır ML bağımlılığı içermez. static/ klasörü bulunmadığında JSON API olarak, ana depoda ise arayüzle birlikte çalışır.

## Kurulum ve Çalıştırma

Python 3.10 veya üzeri gerekir.

~~~bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python test_hata_analizi.py
python app.py
~~~

Üretim (Linux): gunicorn --bind 0.0.0.0:5000 app:app

## API Uç Noktaları

- GET /api/saglik — {"durum": "ok"}.
- POST /api/siniflandir — JSON: {"metin": "çöpler toplanmıyo koku var"}. Sonuçta metin, tahmin, insana_birak, guven, eslesen_kelimeler, adaylar ve neden alanları bulunur. Boş, 2000 karakteri aşan veya T.C. kimlik/cep telefonu numarası desenine uyan metinlerde 400; 32 KiB gövde sınırında 413; hız sınırı aşımında 429 döner.
- GET /api/analiz — data/analiz_sonucu.json (yoksa 404).
- GET /api/ornekler — data/sikayetler.json (yoksa 404).

## Eşikler ve Güvenlik

- **Eşikler:** Güven 0.50, normalize edilmiş birinci-ikinci puan farkı 0.15, SequenceMatcher benzerlik 0.83 (en az 5 harf). 2–3 harfli terimler yalnızca tam eşleşir; uzun sözcüklerde ön-ek eşleşmesi desteklenir.
- **Güven:** 0–1 arası sezgisel skor, kalibre edilmiş olasılık değildir. Adaylar eşleşen sözcük sayılarını gösterir.
- Sözlük önbelleği dosyanın değişiklik zamanı veya boyutu değiştiğinde otomatik yenilenir.
- CORS varsayılan olarak canlı alan adına ve localhost/127.0.0.1 adreslerinin 5000, 8765, 5173, 3000 portlarına izin verir. Üretimde ALLOWED_ORIGINS ortam değişkeni ile virgülle ayrılmış kesin origin listesi tanımlanabilir.
- TRUSTED_PROXY_HOPS varsayılan olarak 0'dır; yalnızca sunucuya doğrudan dış erişim engellendiğinde ve güvenilir reverse proxy iletilen başlıkları güvenli şekilde düzenlediğinde, gerçek proxy sayısına ayarlayın (ör. 1). Yanlış ayar IP bazlı sınırlamayı ve HTTPS algısını bozar.
- IP bazında dakikada 30 sınıflandırma/120 diğer API isteği sınırı uygulanır. Bellek içi sınır her Gunicorn worker'ı için ayrıdır; birden çok worker veya sunucu kullanılıyorsa merkezi proxy düzeyinde de hız sınırı uygulanmalıdır.
- CSP ve diğer güvenlik başlıkları korunmuştur. Statik arayüz harici CDN, inline script veya farklı origin bağlantısı gerektiriyorsa CSP entegrasyon sırasında gözden geçirilmelidir.
- T.C. kimlik/cep telefonu kontrolü desen tabanlıdır; tüm kişisel verileri tanımaz ve tek başına KVKK uyumu sağlamaz. API yanıtları önbelleğe alınmaz.

## Veri ve Analiz Notu

Bu depodaki data/sikayetler.json (13 örnek), data/sozluk.json ve data/analiz_sonucu.json geçici örneklerdir. 115 şikâyetlik nihai veri ve 5×25 anahtar kelimelik sözlük [İçerik Deposu](https://github.com/ardakcz/bursa-sikayet-hatti-icerik) içinde hazırlanır. Dosyaları gerçek veriyle değiştirdikten sonra python test_hata_analizi.py komutunu yeniden çalıştırın.

Birimler: su, yol, temizlik, ulasim, park, insana_birak. Türler: normal, kisa, yazim_hatali, belirsiz. Analizde dogru beklenen etikete eşleşmeleri, yanlis yanlış otomatik yönlendirmeleri, insana_birakilan tüm manuel yönlendirmeleri sayar. Doğru manuel yönlendirmeler her iki sayaçta yer alır.
