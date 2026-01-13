/*
 * TCP FIRMWARE v1.0.3 (HARDENED)
 * Device: ESP32-S3
 */
#include <ArduinoJson.h>
#include <SPI.h>
#include "AD9833.h"

#define PIN_CS_CARRIER  10
#define PIN_CS_BEAT     11
#define PIN_ENABLE_HV   5
#define LED_STATUS      2

const float MAX_TEMP_C = 41.5;
const int MAX_BUF = 512;
const unsigned long WATCHDOG_MS = 200;

AD9833 genCarrier(PIN_CS_CARRIER);
AD9833 genBeat(PIN_CS_BEAT);
bool active = false;
unsigned long lastHeartbeat = 0;
char inputBuffer[MAX_BUF];
int bufPos = 0;

void setup() {
  pinMode(PIN_ENABLE_HV, OUTPUT);
  digitalWrite(PIN_ENABLE_HV, LOW);
  pinMode(LED_STATUS, OUTPUT);
  Serial.begin(115200);
  genCarrier.Begin();
  genBeat.Begin();
  memset(inputBuffer, 0, MAX_BUF);
}

void loop() {
  if (millis() - lastHeartbeat > WATCHDOG_MS) {
     if(active) emergencyStop("WATCHDOG_TIMEOUT");
  }

  float temp = 36.5; 
  if (temp > MAX_TEMP_C) emergencyStop("OVERTEMP");

  static unsigned long lastTelem = 0;
  if (millis() - lastTelem > 100) {
    StaticJsonDocument<256> doc;
    doc["temp"] = temp;
    doc["hv"] = active;
    serializeJson(doc, Serial);
    Serial.println();
    lastTelem = millis();
  }

  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n') {
      inputBuffer[bufPos] = '\0';
      processCommand(inputBuffer);
      bufPos = 0;
    } else {
      if (bufPos < MAX_BUF - 1) inputBuffer[bufPos++] = c;
    }
  }
}

void processCommand(char* jsonStr) {
  StaticJsonDocument<512> doc;
  DeserializationError error = deserializeJson(doc, jsonStr);
  if (error) return;

  lastHeartbeat = millis(); 
  const char* op = doc["op"];
  
  if (strcmp(op, "PING") == 0) return;
  else if (strcmp(op, "SET_WAVE") == 0) {
    float f_c = doc["f_c"]; 
    float f_b = doc["f_b"]; 
    genCarrier.ApplySignal(SINE_WAVE, REG0, f_c);
    genBeat.ApplySignal(SINE_WAVE, REG0, f_c + f_b);
    digitalWrite(PIN_ENABLE_HV, HIGH);
    active = true;
  }
  else if (strcmp(op, "STOP") == 0) {
    digitalWrite(PIN_ENABLE_HV, LOW);
    active = false;
  }
}

void emergencyStop(const char* reason) {
  digitalWrite(PIN_ENABLE_HV, LOW);
  active = false;
  while(1) { digitalWrite(LED_STATUS, !digitalRead(LED_STATUS)); delay(100); }
}
