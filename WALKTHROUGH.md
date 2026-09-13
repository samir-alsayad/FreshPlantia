# FreshPlantia – Parameter-Walkthrough

## 1. Sensorwerte verstehen (Basis für alles)

Beide Sensoren geben einen analogen Wert von **0 bis 1023** aus:

```
0                    512                   1023
├────────────────────┼─────────────────────┤
│ komplett nass/voll │                      │ komplett trocken/leer
```

**Wichtig:** Die Sensoren sind invertiert — mehr Wasser = niedrigerer Wert.

| Zustand | Bodenfeuchte (A0) | Tank-Sensor (A1) |
|---------|-------------------|-----------------|
| Nass / voll | ~200–350 | ~200–350 |
| Mittel | ~400–500 | ~400–500 |
| Trocken / leer | ~600–800 | ~600–800 |

> **Erste Aufgabe beim Einrichten:** Sensor in trockene Erde / leeren Tank halten, Wert im Dashboard ablesen.
> Dann in feuchte Erde / vollen Tank — Werte notieren. Erst danach Schwellwerte setzen.

---

## 2. `moisture_threshold` — Wann ist die Erde trocken?

```
Standard: 500
```

```
Sensorwert:   200 ──────── 500 ──────── 800
                  FEUCHT   ^   TROCKEN
                            └── moisture_threshold
```

**Logik:** Ist `moisture > moisture_threshold` → Erde gilt als trocken.

**Empfehlung:**
- Erst messen, dann setzen
- Eher etwas niedriger als der echte Trockenwert (z. B. 480 statt 500), damit nicht zu früh gepumpt wird

---

## 3. `watering_interval_hours` — Wie oft darf gepumpt werden?

```
Standard: 24 (= max 1× pro Tag)
```

**Logik:** Seit der letzten Bewässerung müssen mindestens X Stunden vergangen sein, bevor erneut gepumpt wird — auch wenn der Boden trocken ist.

```
Letzte Bewässerung
        │
        ▼
   Intervall läuft  ──────────────────────► X Stunden vorbei
        │                                         │
        │  Boden trocken?                         ▼
        └──── gesperrt                     Pumpe darf starten
```

**Für Tests:** Auf `0` oder `1` setzen.
Im Dauerbetrieb: `12–48` je nach Pflanze.

---

## 4. `pump_ml_per_cycle` — Wie viel Wasser pro Zyklus?

```
Standard: 50 ml
```

Zusammen mit `pump_ml_per_second` (Systemeinstellung) berechnet der Pi die Pumpdauer automatisch:

```
Dauer (s) = pump_ml_per_cycle / pump_ml_per_second
Beispiel:   50 ml / 10 ml/s = 5 Sekunden
```

**Faustregel:**
- Kleiner Topf: 30–50 ml
- Größerer Topf: 80–150 ml
- Zu viel → Staunässe; zu wenig → Erde bleibt trocken

---

## 5. Tank — Wann ist er fast leer?

Tank-Sensor-Schwellwert ist standardmäßig `500` (Rohwert) und kann in `config.json` kalibriert werden.

```
Tank-Sensor im Tank auf ~20% Höhe montiert:

Wasser steht ÜBER dem Sensor  →  Wert < 500  →  Tank OK
Wasser steht UNTER dem Sensor →  Wert > 500  →  Tank fast leer → WARNUNG
```

**Was passiert bei Warnung:**
1. Roter Alert erscheint direkt auf der Pflanzenkarte
2. Pumpe wird gesperrt (Trockenlaufschutz)

**Sensor-Position:** Ca. 20 % der Tankhöhe von unten. Je höher montiert, desto früher die Warnung.

---

## 6. `measure_interval_ms` — Wie oft misst der Arduino?

```
Standard: 500 (= alle 0,5 Sekunden)
```

Nur ändern wenn:
- Werte im Dashboard zu sprunghaft → auf `1000` erhöhen
- Sehr schnelle Reaktion gewünscht → auf `250` senken

---

## 7. Kompletter Ablauf zusammengefasst

```
Arduino misst alle 500ms
        │
        ▼
  JSON → Raspberry Pi (Serial oder MQTT)
        │
        ├── Intervall seit letzter Bewässerung noch nicht abgelaufen? → warten
        │
        ├── moisture > moisture_threshold? (Boden feucht) → warten
        │
        ├── Tank leer? → WARNUNG auf Pflanzenkarte, kein Pumpen
        │
        └── Alle Bedingungen erfüllt
                     │
                     ├── Demo-Modus? → Bestätigung abwarten
                     │
                     └── NEIN → PUMP_ON (pump_ml_per_cycle / pump_ml_per_second Sekunden)
                                → PUMP_OFF → last_watered_at aktualisieren
```

---

## 8. Empfohlene Reihenfolge beim ersten Einrichten

| Schritt | Aktion |
|---------|--------|
| 1 | Arduino anschließen, Dashboard öffnen (`http://freshplantia.local:5001`) |
| 2 | Sensor in trockene Erde halten → Wert im Dashboard ablesen |
| 3 | Sensor in feuchte Erde halten → Wert ablesen |
| 4 | `moisture_threshold` zwischen den beiden Werten setzen |
| 5 | Tank-Sensor leer / voll testen — Sensor-Position anpassen |
| 6 | `watering_interval_hours` für Test auf `0` setzen |
| 7 | Automatik beobachten, `pump_ml_per_cycle` anpassen |
| 8 | `pump_ml_per_second` kalibrieren: Pumpe 10s laufen lassen, Wassermenge messen |
| 9 | Werte für Dauerbetrieb finalisieren und speichern |

---

## 9. Datenmodell — Aktuell & Geplant

### Aktuell (v1)

```
Plant
 ├── moisture_threshold
 ├── watering_interval_hours
 ├── pump_ml_per_cycle
 ├── tank_volume_ml        ← Tank-Daten direkt auf Pflanze
 ├── tank_cycles_used
 └── last_watered_at

Sensor: fest verdrahtet (A0 = Erde, A1 = Tank)
Aktive Pflanze: immer genau 1
```

### Geplant (v2)

Im Sinne eines sauberen Datenmodells (1 Tank → 1..* Pflanzen, 1 Pflanze → 1..* Sensoren):

```
Tank
 ├── id
 ├── name
 ├── volume_ml
 └── cycles_used

Plant
 ├── id
 ├── name
 ├── tank_id              → FK → Tank  (mehrere Pflanzen teilen 1 Tank)
 ├── moisture_threshold
 ├── watering_interval_hours
 ├── pump_ml_per_cycle
 └── last_watered_at

Sensor
 ├── id
 ├── plant_id             → FK → Plant
 ├── type                 (soil | tank)
 └── pin / mqtt_topic     (A0, A1, ... oder MQTT-Topic pro Sensor)
```

**Vorteile v2:**
- Mehrere Pflanzen teilen sich einen Tank → Tank-Füllstand korrekt berechnet
- Jede Pflanze bekommt eigenen Sensor-Pin / MQTT-Topic
- Beliebig viele Pflanzen parallel aktiv (nicht mehr nur 1)
- Arduino mit Ethernet Shield published pro Sensor auf eigenem Topic: `freshplantia/sensors/<plant_id>`
