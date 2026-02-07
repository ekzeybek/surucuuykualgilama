// AI-VET Projesi: Sürücü Yorgunluk Tespit Sistemi - Akıllı Uyarı Birimi
const int buzzerPin = 11;        // Buzzer'ın bağlı olduğu dijital pin 
unsigned long alarmBaslangic = 0; // Zaman takibi için
const long maxSure = 3000;       // Alarmın maksimum çalma süresi (3 saniye)
bool alarmCalıyor = false;

void setup() {
  Serial.begin(9600);           // Seri haberleşme başlatılır 
  pinMode(buzzerPin, OUTPUT);
}

void loop() {
  if (Serial.available() > 0) {
    char veri = Serial.read();

    if (veri == '1') {          // Yorgunluk/Uyku algılandı
      if (!alarmCalıyor) {
        digitalWrite(buzzerPin, HIGH);
        alarmBaslangic = millis(); // Zamanı kaydet
        alarmCalıyor = true;
      }
    } 
    else if (veri == '0') {     // Sürücü uyandı / Gözler açıldı
      digitalWrite(buzzerPin, LOW);
      alarmCalıyor = false;
    }
  }

  // GÜVENLİK: Eğer yorgunluk devam etse bile alarm çok uzun sürdüyse sus
  // (Veya tam tersi: Yorgunluk bittikten kısa bir süre sonra susması için)
  if (alarmCalıyor && (millis() - alarmBaslangic >= maxSure)) {
    digitalWrite(buzzerPin, LOW);
    alarmCalıyor = false; 
  }
}