# AI-SAVES · Sürücü Yorgunluk ve Uyku Tespit Sistemi

Milangaz Hacer Demirören MTAL yapay zekâ ile sürücü güvenliği projesi

Erasmus+ KA220-VET · Yapay Zekâ ve Sürdürülebilirlik

Prototip, web kamerasından aldığı görüntüde MediaPipe Face Mesh ile göz noktalarını izler. Göz açıklığı oranı (EAR), gözün dikey açıklığını yatay genişliğine böler. Eşik altında kalan gözler belirli bir süre kapalı kaldığında ekranda uyarı çıkar. Arduino bağlandığında iki gözün uzun süre kapalı kalması buzzer’ı da çalıştırır.

[Proje videosu](https://www.youtube.com/shorts/emdsivgCNs4)

## Kurulum

Python 3.9–3.12, web kamerası ve OpenCV penceresini açabilecek bir masaüstü oturumu gerekir. Sabitlenen MediaPipe sürümü mevcut Face Mesh API’sini sağlar.

```bash
git clone https://github.com/ekzeybek/surucuuykualgilama.git
cd surucuuykualgilama
python -m venv .venv
```

Sanal ortamı Linux ve macOS’ta `source .venv/bin/activate`, Windows PowerShell’de `.venv\Scripts\Activate.ps1` ile etkinleştir. Ardından bağımlılıkları kurup kamera modunu başlat.

```bash
python -m pip install -r requirements.txt
python eys.py --no-arduino
```

Varsayılan kamera açılmazsa `--camera 1` ile diğer kamerayı dene ve işletim sisteminin kamera iznini kontrol et. Uygulamayı kapatmak için görüntü penceresinde **Q** veya **Esc** tuşuna bas.

## Arduino ile çalıştırma

1. Arduino IDE’de `eyes` adlı bir sketch oluşturup [eyes.ino](eyes.ino) içeriğini yükle.
2. Uygun voltajlı aktif bir buzzer’ın sinyal bağlantısını **D11**’e, toprak bağlantısını **GND**’ye bağla. Modülün ayrı bir besleme pini varsa üreticisinin bağlantı şemasını izle.
3. Arduino IDE’deki seri portu öğren, Seri Monitör’ü kapat ve Python uygulamasına portu ver.

```bash
python eys.py --port /dev/ttyACM0
python eys.py --port COM3
```

İlk komut Linux, ikinci komut Windows örneği. Komutlardan birini kendi portunla çalıştır. Varsayılan port `/dev/ttyUSB0`, baud hızı **9600**. Bağlantı kurulamazsa uygulama ekran uyarılarıyla devam eder.

## Eşikler ve uyarılar

| Durum | Varsayılan davranış |
| --- | --- |
| İki göz 1,5 saniye kapalı | Ekranda uyku uyarısı, Arduino’da en fazla 3 saniyelik ses |
| Tek göz 2,25 saniye kapalı | Ekranda yorgunluk belirtisi |
| Yüz görünmüyor veya göz ölçümü alınamıyor | Durum ekranda gösterilir, kapanma süresi sıfırlanır ve buzzer susar |

Sesli uyarı, kesintisiz bir iki-göz uyarısı boyunca bir kez çalar. Seri protokolde `1` sesli uyarıyı başlatır, `0` ve `2` buzzer’ı susturur. İki göz için süreyi `--closed-seconds`, varsayılan `0.25` EAR eşiğini `--ear-threshold` ile değiştirebilirsin. Tek göz eşiği, seçtiğin sürenin 1,5 katıdır. Tüm seçenekleri görmek için `python eys.py --help` çalıştır.

Bu bir eğitim prototipidir. Testleri araç park hâlindeyken veya masa başında yap. Işık, gözlük ve kamera açısı ölçümü etkileyebilir. Yorgun hissediyorsan güvenli bir yerde durup mola ver.
