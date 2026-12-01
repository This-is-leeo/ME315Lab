#include <Arduino.h>
#include <HX711.h>

// Original ESP32 / ESP32S development board. Numbers are GPIO labels.
constexpr uint8_t TC_SCK = 17;  // TX2: adjacent to GPIO16 on the right header.
constexpr uint8_t TC_SO = 16;   // RX2 (original ESP32-WROOM board).
// Four consecutive left-header pins, top to bottom with USB at the bottom.
constexpr uint8_t TC_CS[] = {25, 26, 27, 14};  // TC1, TC2, TC3, TC4
constexpr size_t TC_COUNT = sizeof(TC_CS) / sizeof(TC_CS[0]);
constexpr uint8_t HX_DT = 32;
constexpr uint8_t HX_SCK = 33;
constexpr uint32_t REPORT_MS = 1000;
constexpr uint8_t TARE_SAMPLES = 10;
constexpr uint32_t TARE_TIMEOUT_MS = 3000;

enum class TemperatureStatus { Ok, OpenProbe, InvalidFrame };
struct TemperatureReading {
  TemperatureStatus status;
  float celsius;
  uint16_t raw;
};

HX711 loadCell;
uint32_t lastReport = 0;
int64_t loadSum = 0;
uint32_t loadSamples = 0;
bool saturatedThisWindow = false;
bool tareSet = false;
long tareOffset = 0;
bool tarePending = false;
uint32_t tareStarted = 0;
int64_t tareSum = 0;
uint8_t tareSamples = 0;

TemperatureReading readThermocouple(uint8_t cs) {
  uint16_t raw = 0;
  digitalWrite(cs, LOW);
  delayMicroseconds(10);
  for (uint8_t bit = 0; bit < 16; ++bit) {
    digitalWrite(TC_SCK, HIGH);
    delayMicroseconds(10);
    raw = static_cast<uint16_t>((raw << 1) | digitalRead(TC_SO));
    digitalWrite(TC_SCK, LOW);
    delayMicroseconds(10);
  }
  // Release the shared SO line and start this channel's next conversion.
  digitalWrite(cs, HIGH);
  if (raw & 0x8002) return {TemperatureStatus::InvalidFrame, NAN, raw};
  if (raw & 0x0004) return {TemperatureStatus::OpenProbe, NAN, raw};
  return {TemperatureStatus::Ok, ((raw >> 3) & 0x0FFF) * 0.25f, raw};
}

void pollLoadCell() {
  // Never wait for an absent HX711: temperatures keep updating independently.
  if (!loadCell.is_ready()) return;
  const long raw = loadCell.read();
  if (raw == 8388607L || raw == -8388608L) {
    saturatedThisWindow = true;
    return;
  }
  loadSum += raw;
  ++loadSamples;

  if (tarePending) {
    tareSum += raw;
    if (++tareSamples == TARE_SAMPLES) {
      tareOffset = static_cast<long>(tareSum / tareSamples);
      tareSet = true;
      tarePending = false;
      Serial.println("Tare complete. Zeroed counts are relative to this load.");
    }
  }
}

void handleCommands() {
  while (Serial.available()) {
    const char command = static_cast<char>(Serial.read());
    if (command == 't' || command == 'T') {
      tarePending = true;
      tareStarted = millis();
      tareSum = 0;
      tareSamples = 0;
      Serial.println("Taring: keep the load steady for the next 10 samples...");
    }
  }
  if (tarePending && millis() - tareStarted >= TARE_TIMEOUT_MS) {
    tarePending = false;
    Serial.println("Tare failed: not enough valid HX711 samples. Previous tare retained.");
  }
}

void reportReadings() {
  Serial.printf("%lu ms", static_cast<unsigned long>(millis()));
  for (size_t channel = 0; channel < TC_COUNT; ++channel) {
    const TemperatureReading reading = readThermocouple(TC_CS[channel]);
    Serial.printf(" | TC%u=", static_cast<unsigned int>(channel + 1));
    switch (reading.status) {
      case TemperatureStatus::Ok:
        Serial.printf("%.2f C", reading.celsius);
        break;
      case TemperatureStatus::OpenProbe:
        Serial.print("OPEN");
        break;
      case TemperatureStatus::InvalidFrame:
        Serial.printf("WIRING_ERROR(0x%04X)", static_cast<unsigned int>(reading.raw));
        break;
    }
  }

  if (saturatedThisWindow) {
    Serial.print(" | HX711=SATURATED (check wiring/excitation/load)");
  } else if (loadSamples == 0) {
    Serial.print(" | HX711=NO_DATA (check power/DT/SCK)");
  } else {
    const long average = static_cast<long>(loadSum / loadSamples);
    Serial.printf(" | HX711 raw=%ld", average);
    if (tareSet && !tarePending) {
      Serial.printf(" | zeroed=%ld counts", average - tareOffset);
    } else {
      Serial.print(tarePending ? " | tare=PENDING" : " | tare=NOT_SET");
    }
    Serial.printf(" | samples=%lu", static_cast<unsigned long>(loadSamples));
  }
  Serial.println();
  loadSum = 0;
  loadSamples = 0;
  saturatedThisWindow = false;
}

void setup() {
  Serial.begin(9600);
  // Deselect every converter before using their shared clock and data lines.
  for (uint8_t cs : TC_CS) {
    digitalWrite(cs, HIGH);
    pinMode(cs, OUTPUT);
  }
  digitalWrite(TC_SCK, LOW);
  pinMode(TC_SCK, OUTPUT);
  pinMode(TC_SO, INPUT_PULLUP);

  digitalWrite(HX_SCK, LOW);
  loadCell.begin(HX_DT, HX_SCK, 128);  // Channel A, gain 128.
  pinMode(HX_DT, INPUT_PULLUP);       // Unplugged DT defaults to not-ready.

  Serial.println("\nFour thermocouples + HX711 test | 9600 baud");
  Serial.println("TC SCK=17 SO=16 CS=25,26,27,14 | HX DT=32 SCK=33");
  Serial.println("HX711 output is ADC counts, NOT calibrated force or mass.");
  Serial.println("Send t to tare at the current load. Tare is lost on reset.");
  lastReport = millis();  // First report after 1 s, allowing TC conversion.
}

void loop() {
  handleCommands();
  pollLoadCell();
  const uint32_t now = millis();
  if (now - lastReport >= REPORT_MS) {
    lastReport = now;
    reportReadings();
  }
  delay(1);
}
