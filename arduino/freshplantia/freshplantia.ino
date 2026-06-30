#include <ArduinoJson.h>
#include <Servo.h>
#include <SPI.h>
#include <Ethernet.h>
#include <PubSubClient.h>

// --- Pins ---
#define ERDE_PIN   A0
#define TANK_PIN   A1
#define SERVO_PIN  9

// --- Servo ---
Servo waterServo;
bool servoActive = false;

#define SERVO_OPEN   180
#define SERVO_CLOSED 0

int measureInterval = 500; // ms

// --- Ethernet / MQTT ---
// MAC-Adresse: beliebig, muss im Netz eindeutig sein
byte mac[] = { 0xDE, 0xAD, 0xBE, 0xEF, 0xFE, 0xED };

// IP des Raspberry Pi (MQTT Broker)
IPAddress mqttServer(192, 168, 178, 68);

EthernetClient ethClient;
PubSubClient   mqttClient(ethClient);

bool mqttMode = false; // wird true wenn Ethernet Shield erkannt wird

const char* TOPIC_SENSORS = "freshplantia/sensors";
const char* TOPIC_CMD     = "freshplantia/cmd";

// --- MQTT Callback (eingehende Befehle vom Pi) ---
void mqttCallback(char* topic, byte* payload, unsigned int length) {
  String cmd = "";
  for (unsigned int i = 0; i < length; i++) {
    cmd += (char)payload[i];
  }
  cmd.trim();

  if (cmd == "PUMP_ON") {
    waterServo.write(SERVO_OPEN);
    servoActive = true;
  } else if (cmd == "PUMP_OFF") {
    waterServo.write(SERVO_CLOSED);
    servoActive = false;
  }
}

void mqttReconnect() {
  if (mqttClient.connect("FreshPlantiaArduino")) {
    mqttClient.subscribe(TOPIC_CMD);
  }
}

void publishSensors(int erde, int tank) {
  StaticJsonDocument<128> doc;
  doc["erde"] = erde;
  doc["tank"] = tank;
  doc["pump"] = servoActive;

  char buf[128];
  serializeJson(doc, buf);
  mqttClient.publish(TOPIC_SENSORS, buf);
}

// --- Setup ---
void setup() {
  Serial.begin(9600);
  waterServo.attach(SERVO_PIN);
  waterServo.write(SERVO_CLOSED);

  // Ethernet initialisieren — schlägt lautlos fehl wenn kein Shield vorhanden
  if (Ethernet.begin(mac) != 0) {
    mqttMode = true;
    mqttClient.setServer(mqttServer, 1883);
    mqttClient.setCallback(mqttCallback);
  }
}

// --- Loop ---
void loop() {
  int erde = analogRead(ERDE_PIN);
  int tank = analogRead(TANK_PIN);

  if (mqttMode) {
    // MQTT Modus
    if (!mqttClient.connected()) {
      mqttReconnect();
    }
    mqttClient.loop();
    publishSensors(erde, tank);
  } else {
    // Serial Modus (Fallback ohne Ethernet Shield)
    StaticJsonDocument<128> doc;
    doc["erde"] = erde;
    doc["tank"] = tank;
    doc["pump"] = servoActive;

    serializeJson(doc, Serial);
    Serial.println();

    if (Serial.available() > 0) {
      String cmd = Serial.readStringUntil('\n');
      cmd.trim();
      if (cmd == "PUMP_ON") {
        waterServo.write(SERVO_OPEN);
        servoActive = true;
      } else if (cmd == "PUMP_OFF") {
        waterServo.write(SERVO_CLOSED);
        servoActive = false;
      }
    }
  }

  delay(measureInterval);
}
