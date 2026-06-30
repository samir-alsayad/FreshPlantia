# FreshPlantia – Setup-Anleitung

## 1. Komponenten & Verkabelung

### Pinbelegung Arduino

| Komponente                      | Komponenten-Pin | Arduino-Pin |
|---------------------------------|-----------------|-------------|
| Bodenfeuchte-Sensor (Erde)      | VCC             | 5V          |
| Bodenfeuchte-Sensor (Erde)      | GND             | GND         |
| Bodenfeuchte-Sensor (Erde)      | AOUT            | A0          |
| Feuchtigkeitssensor (Tank)      | VCC             | 5V          |
| Feuchtigkeitssensor (Tank)      | GND             | GND         |
| Feuchtigkeitssensor (Tank)      | AOUT            | A1          |
| Servo (Pumpensteuerung)         | Signal          | Pin 9       |
| Servo                           | VCC             | 5V          |
| Servo                           | GND             | GND         |
| Ethernet Shield W5100           | (steckt auf Arduino) | SPI: 10–13 |
| Raspberry Pi                    | USB-Kabel       | USB (Serial-Modus) |

> Die Pumpe wird über den Servo visualisiert (0° = aus, 180° = an).

> Der Ethernet Shield W5100 steckt direkt auf den Arduino — keine extra Verkabelung nötig. SPI-Pins (10–13) werden vom Shield intern genutzt.

---

### Verkabelungsdiagramm (ASCII)

```
                        ARDUINO (Funduino)
                       ┌──────────────────┐
   Sensor Erde (A0)    │                  │
         AOUT ────────►│ A0               │
         VCC  ─────────│ 5V               │
         GND  ─────────│ GND              │
                       │                  │
   Sensor Tank (A1)    │                  │
         AOUT ────────►│ A1               │
         VCC  ─────────│ 5V               │
         GND  ─────────│ GND              │
                       │                  │
   Servo               │                  │
         Signal ◄──────│ Pin 9            │
         VCC  ─────────│ 5V               │
         GND  ─────────│ GND              │
                       │                  │
   [Ethernet Shield W5100 aufgesteckt]    │
                       │ RJ45 ────────────┤──► Netzwerk / Router
                       │                  │
   Raspberry Pi        │ USB ─────────────│──► USB (Serial-Modus)
                       └──────────────────┘

   Tank-Sensor-Platzierung:
   ┌─────────────────┐
   │    Wassertank   │
   │                 │
   │  ← Sensor hier  │  ← auf ca. 20% Füllhöhe befestigen
   │~~~~~~~~~~~~~~~~~│  ← Wasserstand
   │_________________│
```

> Den Tank-Sensor auf ca. 20 % der Tankhöhe innen befestigen.
> Ist der Sensor trocken (Wert < 500), gilt der Tank als fast leer → Warnung.

---

## 2. Arduino – Bibliotheken & Upload

### Schritt 1: Arduino IDE installieren
Arduino IDE herunterladen: https://www.arduino.cc/en/software

### Schritt 2: Bibliotheken installieren
In der Arduino IDE: **Sketch → Bibliothek einbinden → Bibliotheken verwalten**

| Bibliothek    | Autor              | Modus         |
|---------------|--------------------|---------------|
| `ArduinoJson` | Benoit Blanchon    | Serial + MQTT |
| `Servo`       | (eingebaut)        | Serial + MQTT |
| `Ethernet`    | (eingebaut)        | MQTT          |
| `SPI`         | (eingebaut)        | MQTT          |
| `PubSubClient`| Nick O'Leary       | MQTT          |

> Suchbegriff: `ArduinoJson` (>= 7.x), `PubSubClient`

### Schritt 3: Sketch hochladen
1. `arduino/freshplantia/freshplantia.ino` in der Arduino IDE öffnen
2. Board: **Werkzeuge → Board → Arduino Uno** (bzw. passendes Funduino-Board)
3. Port: **Werkzeuge → Port → COM3** (Windows) oder **/dev/ttyUSB0** (Linux/Pi)
4. Upload-Pfeil klicken

### Schritt 4: Verbindungsmodus prüfen
**Serial-Modus** (kein Ethernet Shield): Serieller Monitor (Baud 9600) zeigt:
```json
{"erde":520,"tank":680,"pump":false}
```

**MQTT-Modus** (Ethernet Shield gesteckt): Arduino published auf `freshplantia/sensors`, empfängt Befehle auf `freshplantia/cmd`. Kein serieller Output mehr.

---

## 3. Raspberry Pi – Software

### Schritt 1: System aktualisieren
```bash
sudo apt update && sudo apt upgrade -y
```

### Schritt 2: Mosquitto MQTT Broker installieren
```bash
sudo apt install -y mosquitto mosquitto-clients
sudo systemctl enable mosquitto
sudo systemctl start mosquitto
```

Mosquitto-Konfiguration für externe Verbindungen:
```bash
sudo nano /etc/mosquitto/conf.d/freshplantia.conf
```
Inhalt:
```
listener 1883
allow_anonymous true
```
```bash
sudo systemctl restart mosquitto
```

### Schritt 3: Abhängigkeiten installieren
```bash
cd ~/FreshPlantia/raspberry_pi
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Schritt 4: Serial-Port prüfen (nur Serial-Modus)
```bash
ls /dev/tty*
```
Typisch: `/dev/ttyUSB0` oder `/dev/ttyACM0`

Falls Zugriffsfehler:
```bash
sudo usermod -aG dialout $USER
# danach Pi neu starten
```

### Schritt 5: App starten
```bash
source .venv/bin/activate
python app.py
```
Dashboard: `http://freshplantia.local:5001`

SSH-Zugang (kein Passwort nötig nach Key-Setup):
```bash
ssh samir@freshplantia.local
```

---

## 4. Konfiguration (`config.json`)

Alle Parameter können im Dashboard unter **Einstellungen** zur Laufzeit geändert werden — kein Neustart nötig.

| Parameter              | Bedeutung                                              | Standard         |
|------------------------|--------------------------------------------------------|------------------|
| `connection`           | Kommunikationsmodus: `"serial"` oder `"mqtt"`          | `"serial"`       |
| `serial_port`          | USB-Port des Arduino (Serial-Modus)                    | `/dev/ttyUSB0`   |
| `mqtt_broker`          | IP/Hostname des MQTT Brokers (MQTT-Modus)              | `"localhost"`    |
| `mqtt_port`            | Port des MQTT Brokers                                  | `1883`           |
| `measure_interval_ms`  | Messintervall des Arduino (ms)                         | `500`            |
| `demo_mode`            | Bewässerung erfordert manuelle Bestätigung             | `false`          |
| `pump_ml_per_second`   | Pumpenleistung in ml/s (für Zeitberechnung)            | `10`             |

### Auf MQTT umschalten
In `config.json` setzen:
```json
{
  "connection": "mqtt",
  "mqtt_broker": "localhost"
}
```

Pi-IP im Arduino-Code (`freshplantia.ino`) anpassen:
```cpp
IPAddress mqttServer(192, 168, 178, 68); // Pi-IP eintragen
```

---

## 5. Autostart beim Pi-Boot (optional)

```bash
sudo nano /etc/systemd/system/freshplantia.service
```

```ini
[Unit]
Description=FreshPlantia Bewässerungssystem
After=network.target

[Service]
ExecStart=/home/samir/FreshPlantia/raspberry_pi/.venv/bin/python /home/samir/FreshPlantia/raspberry_pi/app.py
WorkingDirectory=/home/samir/FreshPlantia/raspberry_pi
Restart=always
User=samir

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable freshplantia
sudo systemctl start freshplantia
sudo systemctl status freshplantia
```

---

## 6. Systemtest – Checkliste

**Serial-Modus:**
- [ ] Serieller Monitor zeigt JSON: `{"erde":..., "tank":..., "pump":false}`
- [ ] Trockener Bodenfeuchte-Sensor → Wert < Schwellwert → Trocken-Anzeige im Dashboard
- [ ] Leerer Tank-Sensor → Wert < 500 → Warnung erscheint im Dashboard
- [ ] Erde trocken + Intervall abgelaufen → Pumpe startet automatisch

**MQTT-Modus:**
- [ ] Mosquitto läuft: `sudo systemctl status mosquitto`
- [ ] Arduino published: `mosquitto_sub -t freshplantia/sensors`
- [ ] Pi sendet Befehle: `mosquitto_pub -t freshplantia/cmd -m PUMP_ON`
- [ ] `config.json` hat `"connection": "mqtt"`

**Allgemein:**
- [ ] Dashboard unter `http://<pi-ip>:5001` erreichbar
- [ ] Live-Werte aktualisieren alle 2 Sekunden
- [ ] Manueller Pump-Button funktioniert
- [ ] Einstellungen speichern und wirken ohne Neustart
- [ ] Alert erscheint auf der richtigen Pflanzenkarte

---

## 7. Fehlerbehebung

| Problem                                    | Lösung                                                        |
|--------------------------------------------|---------------------------------------------------------------|
| `SerialException: could not open port`     | Port in `config.json` prüfen, `dialout`-Gruppe gesetzt?       |
| MQTT: Arduino verbindet nicht              | Pi-IP im Arduino-Code korrekt? Mosquitto läuft?               |
| MQTT: Keine Daten im Dashboard             | `mosquitto_sub -t freshplantia/sensors` testen                |
| Servo dreht nicht                          | Verkabelung Pin 9 prüfen                                      |
| Tank-Sensor zeigt immer leer               | Sensor-Position im Tank prüfen (zu hoch montiert?)            |
| Dashboard nicht erreichbar                 | `http://freshplantia.local:5001` — oder `hostname -I` für IP  |
| JSON-Fehler im Log                         | Arduino neu flashen, Baud-Rate beidseitig 9600                |
| Pumpe startet nicht automatisch            | Intervall abgelaufen? Boden trocken? Tank nicht leer?         |
| Alert erscheint nicht auf Pflanzenkarte    | DB-Migration: `freshplantia.db` löschen und neu starten       |
