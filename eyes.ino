// AI-SAVES: Sürücü Yorgunluk ve Uyku Tespit Sistemi
const int buzzerPin = 11;
const unsigned long alarmDurationMs = 3000;
unsigned long alarmStartedAt = 0;
bool alarmActive = false;
bool closedEyesWarning = false;

void setup() {
  pinMode(buzzerPin, OUTPUT);
  digitalWrite(buzzerPin, LOW);
  Serial.begin(9600);
}

void loop() {
  while (Serial.available() > 0) {
    const char command = Serial.read();

    if (command == '1' && !closedEyesWarning) {
      closedEyesWarning = true;
      alarmActive = true;
      alarmStartedAt = millis();
      digitalWrite(buzzerPin, HIGH);
    } else if (command == '0' || command == '2') {
      closedEyesWarning = false;
      alarmActive = false;
      digitalWrite(buzzerPin, LOW);
    }
  }

  if (alarmActive && millis() - alarmStartedAt >= alarmDurationMs) {
    alarmActive = false;
    digitalWrite(buzzerPin, LOW);
  }
}
