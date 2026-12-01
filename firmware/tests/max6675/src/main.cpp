#include <Arduino.h>

// ESP32 GPIO numbers, not physical header positions.
constexpr uint8_t THERMOCOUPLE_SCK = 18;
constexpr uint8_t THERMOCOUPLE_CS = 23;
constexpr uint8_t THERMOCOUPLE_SO = 19;
constexpr uint32_t SAMPLE_INTERVAL_MS = 1000;

enum class ThermocoupleStatus { Ok, OpenProbe, InvalidFrame };

struct ThermocoupleReading {
  ThermocoupleStatus status;
  float celsius;
  uint16_t raw;
};

void beginThermocouple() {
  // CS high starts conversion; allow at least 220 ms before reading.
  digitalWrite(THERMOCOUPLE_CS, HIGH);
  pinMode(THERMOCOUPLE_CS, OUTPUT);
  digitalWrite(THERMOCOUPLE_SCK, LOW);
  pinMode(THERMOCOUPLE_SCK, OUTPUT);
  pinMode(THERMOCOUPLE_SO, INPUT);
}

// Call no faster than once every 250 ms. No external sensor library needed.
ThermocoupleReading readThermocouple() {
  uint16_t raw = 0;
  digitalWrite(THERMOCOUPLE_CS, LOW);
  delayMicroseconds(10);

  for (uint8_t bit = 0; bit < 16; ++bit) {
    digitalWrite(THERMOCOUPLE_SCK, HIGH);
    delayMicroseconds(10);
    raw = static_cast<uint16_t>((raw << 1) | digitalRead(THERMOCOUPLE_SO));
    digitalWrite(THERMOCOUPLE_SCK, LOW);
    delayMicroseconds(10);
  }

  digitalWrite(THERMOCOUPLE_CS, HIGH);

  // D15 and D1 should be zero. D0 is tri-stated and is ignored.
  if (raw & 0x8002) {
    return {ThermocoupleStatus::InvalidFrame, NAN, raw};
  }
  if (raw & 0x0004) {
    return {ThermocoupleStatus::OpenProbe, NAN, raw};
  }

  return {ThermocoupleStatus::Ok, ((raw >> 3) & 0x0FFF) * 0.25f, raw};
}

void setup() {
  Serial.begin(9600);
  beginThermocouple();
  Serial.println("\nMAX6675 thermocouple test");
  Serial.println("SCK=18, CS=23, SO=19 | module VCC=3.3V");
  delay(500);  // Wait for the initial conversion.
}

void loop() {
  const ThermocoupleReading reading = readThermocouple();

  switch (reading.status) {
    case ThermocoupleStatus::Ok:
      Serial.printf("Temperature: %.2f C | %.2f F\n",
                    reading.celsius, reading.celsius * 1.8f + 32.0f);
      break;
    case ThermocoupleStatus::OpenProbe:
      Serial.println("ERROR: Thermocouple disconnected. Check T+ and T- terminals.");
      break;
    case ThermocoupleStatus::InvalidFrame:
      Serial.printf("ERROR: Invalid data (0x%04X). Check power and signal wiring.\n",
                    static_cast<unsigned int>(reading.raw));
      break;
  }

  delay(SAMPLE_INTERVAL_MS);
}
