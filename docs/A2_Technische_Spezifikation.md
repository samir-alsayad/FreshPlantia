# A2 — Technische Spezifikation: FreshPlantia

Status: Aktualisiert (Prototyp-Entscheidungen eingearbeitet) · Stand: 2026-06-02

---

## 1. Systemarchitektur (Prototyp)

```
   ┌───────────────────────────────────────────────┐
   │               Raspberry Pi                    │
   │   ─ Flask (Dashboard + Logik)                 │
   │   ─ SQLite (Historie)                         │
   │   ─ Python Serial-Reader                      │
   └───────────────┬───────────────────────────────┘
                   │ USB (Serial)
                   │
   ┌───────────────┴────────────────┐
   │  Arduino / Funduino Uno        │
   │  ─ Bodenfeuchte-Sensor (A0)    │
   │  ─ Tank-Feuchte-Sensor  (A1)   │
   │  ─ Relais + Pumpe (Pin 5)      │
   └────────────────────────────────┘
                   ↕ Browser
         Handy / PC im selben Netz
```

**Prototyp-Prinzip:** Pi = Gehirn + UI-Server. Arduino = Sensorik + Aktorik. Kommunikation ausschließlich per USB-Serial (kein WLAN, kein MQTT).

> **Hinweis zur Produktvision:** Die ursprüngliche Architektur sah ESP32-Nodes mit WLAN/MQTT vor. Für den Schulprototyp wurde bewusst vereinfacht — Begründung siehe Abschnitt 3.

---

## 2. Hardware-Bestandteile (Bill of Materials)

### 2.1 Zentrale (1×)

| Bauteil | Spezifikation | Zweck |
|---|---|---|
| Raspberry Pi (vorhanden) | beliebiges Modell mit USB | Logik, Dashboard, Datenhaltung |
| microSD | 16 GB+ | Raspberry Pi OS + Daten |
| Netzteil | 5 V / 2,5 A USB-C | Stromversorgung Pi |

### 2.2 Topf-Node (Prototyp: 1×)

| Bauteil | Spezifikation | Zweck |
|---|---|---|
| Arduino Uno / Funduino | vorhanden | Mikrocontroller |
| Kapazitiver Bodenfeuchte-Sensor | analog, 3,3–5 V | Bodenfeuchte → A0 |
| Kapazitiver Feuchte-Sensor (Tank) | analog, 3,3–5 V | Wasserstand Tank → A1 |
| Mini-Tauchpumpe | 5 V DC, ~100 l/h | Wasserförderung |
| Relais-Modul | 1-Kanal, 5 V, opto-isoliert | Pumpensteuerung → Pin 5 |
| Silikonschlauch | Ø 6 mm | Wasserleitung |
| USB-Kabel | Arduino → Pi | Stromversorgung + Serial |

### 2.3 Entfallen (Prototyp)

| Bauteil | Grund |
|---|---|
| ESP32 | Arduino + USB reicht für Prototyp |
| HX711 + Wägezelle | Ersetzt durch zweiten Feuchtigkeitssensor am Tank |
| Mosquitto / MQTT | Nicht nötig bei direkter USB-Verbindung |
| Node-RED | Ersetzt durch Flask (Python) |
| Touch-Display (7") | Pi stellt Dashboard per Browser bereit |
| DHT22, BH1750 | V2-Feature, nicht im Prototyp |

---

## 3. Kommunikation: Pi ↔ Arduino

### 3.1 Protokoll-Wahl (Prototyp)

| Option | Komplexität | Offline-fähig | Gewählt |
|---|---|---|---|
| **USB Serial** | minimal | ja | ✅ **Prototyp** |
| WLAN + MQTT | mittel | ja (Pi als AP) | Produktvision |
| Bluetooth | mittel | ja | nein |

**Begründung:** Für einen einzelnen Topf-Node ist WLAN unnötig. USB ist zuverlässig, benötigt keine Netzwerk-Konfiguration und reduziert Fehlerquellen im Schulbetrieb.

### 3.2 Datenformat (Serial, JSON)

Arduino → Pi (alle 500 ms):
```json
{"moisture": 520, "tank": 280, "pump": false}
```

Pi → Arduino (bei Bedarf):
```
PUMP_ON\n
PUMP_OFF\n
```

### 3.3 Messwert-Interpretation

| Wert | Bereich | Bedeutung |
|---|---|---|
| `moisture` | 0–1023 | > 500 = trocken, < 500 = feucht |
| `tank` | 0–1023 | < 500 = Wasser vorhanden, > 500 = fast leer (Warnung) |
| `pump` | bool | Pumpenstatus zum Zeitpunkt der Messung |

---

## 4. Wasserstandsmessung: Sensorlösung

### Entscheidung: Zweiter Feuchtigkeitssensor statt Wägezelle

| Variante | Aufwand | Kosten | Genauigkeit | Gewählt |
|---|---|---|---|---|
| HX711 + Wägezelle | hoch | ~15 € | ±1 g (Milliliter) | nein |
| Ultraschall HC-SR04 | mittel | ~3 € | ±1 cm | nein |
| **Zweiter Feuchte-Sensor** | **minimal** | **0 €** | analoger Rohwert, logisch leer/OK | ✅ |

**Begründung:** Der Sensor liefert einen analogen Rohwert. Für den Prototyp wird daraus nur der robuste Zustand „Tank fast leer / Tank OK" abgeleitet. Ein zweiter kapazitiver Sensor wird auf ca. 20 % Tankhöhe montiert — ist er trocken, gilt der Tank als fast leer und die Pumpe wird gesperrt.

---

## 5. Software-Stack

| Schicht | Technologie |
|---|---|
| OS (Pi) | Raspberry Pi OS |
| Logik + Serial | Python 3 + PySerial |
| Web-Dashboard | Flask |
| Datenbank | SQLite |
| Firmware (Arduino) | Arduino C++ + ArduinoJson |
| Konfiguration | config.json (live änderbar per Dashboard) |

---

## 6. Konfigurierbare Parameter

Alle Schwellwerte und Zeitwerte sind ohne Neustart im Dashboard änderbar:

| Parameter | Bedeutung | Standard |
|---|---|---|
| `moisture_threshold` | Bodenfeuchte: > Wert = trocken | 500 |
| `tank_low_threshold` | Tank: > Wert = fast leer | 500 |
| `dry_duration_seconds` | Trockenzeit bis Pumpe startet | 300 |
| `pump_duration_seconds` | Pumpdauer pro Zyklus | 3 |
| `measure_interval_ms` | Messrate Arduino | 500 |

---

## 7. Sicherheit & Ausfallszenarien

| Szenario | Mechanismus |
|---|---|
| Tank leer | Tank-Sensor > Schwellwert → Dashboard-Alarm, Pumpe gesperrt |
| Erde dauerhaft trocken | Trocken-Timer läuft ab → Pumpe startet automatisch |
| Pumpe läuft zu lang | Feste Pumpdauer (`pump_duration_seconds`) hardcoded begrenzt |
| Arduino trennt sich | PySerial reconnect-Loop alle 5 s |

---

## 8. Offene Entscheidungen (Produktvision / V2)

1. ESP32-Nodes mit WLAN/MQTT für mehrere Töpfe gleichzeitig
2. Touch-Display mit Kiosk-Modus (Chromium)
3. Lichtsensor (BH1750) und Temperatursensor (DHT22)
4. Batteriebetrieb der Nodes
5. Füllstands-Anzeige in Prozent (Ultraschall oder Wägezelle)
