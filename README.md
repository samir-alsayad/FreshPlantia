<div align="center">

# 🌱 FreshPlantia

**Aus zwei analogen Feuchtesensoren entsteht eine verlässliche Bewässerungslogik.**

Arduino misst, Raspberry Pi ordnet Ereignisse ein, das Dashboard macht Entscheidungen sichtbar — bedarfsgerechte Pflanzenbewässerung ohne Cloud.

`Arduino (C++)` · `Raspberry Pi` · `Python / Flask` · `SQLite` · `Serial & MQTT`

</div>

---

## Aus zwei Sensoren wird eine verlässliche Bewässerungsentscheidung

FreshPlantia entstand als Schulprojekt mit begrenzten technischen Ressourcen. Statt teurer Füllstandstechnik oder einer großen Sensorausstattung nutzt der Prototyp zwei kapazitive Feuchtigkeitssensoren: einen für die Erde und einen im Tank. Beide liefern analoge Rohwerte. Die eigentliche Leistung des Systems ist, aus diesen einfachen Signalen die **relevanten Ereignisse** abzuleiten und daraus zuverlässig zu handeln.

FreshPlantia versucht also nicht, aus einem einzelnen Rohwert exakt zu erraten, wie viel Wasser eine Pflanze gerade braucht. Es beantwortet die Fragen, die für die Steuerung wirklich zählen:

- **Wann war die Erde zuletzt nachweislich nass?** Ab einer eigenen oder extern erkannten Nassphase startet die festgelegte Wartezeit neu.
- **Ist diese Wartezeit abgelaufen und die Erde jetzt trocken?** Erst dann kommt automatische Bewässerung überhaupt infrage.
- **Ist zusätzliches Wasser im Topf angekommen?** Das kann manuelles Gießen, Regen oder eine andere Ursache sein; entscheidend ist die Zustandsänderung, nicht ihre Ursache.
- **Wurde der Tank nach einer Leerphase wieder aufgefüllt?** Dann setzt das System seine bekannte Tankkapazität als Ausgangspunkt und rechnet den Verbrauch über eigene Gießzyklen fort.

> **Die Idee:** Wenige, verfügbare Bauteile werden nicht als Einschränkung behandelt. Durch eine klare Zustands- und Ereignislogik entsteht daraus ein System, das unnötiges Gießen verhindert, den Tankverbrauch nachvollziehbar hält und ohne Cloud funktioniert.

<div align="center">
<img src="assets/screenshots/dashboard.png" width="800" alt="FreshPlantia Dashboard">
<br><em>Das Live-Dashboard: Pflanzenstatus, Tankstand, Bewässerungslogik und Urlaubsplanung.</em>
</div>

---

## Wie es funktioniert

```
   Topf-Node (Arduino Uno)                 Zentrale (Raspberry Pi)
  ┌────────────────────────┐              ┌──────────────────────────┐
  │ Bodenfeuchte-Sensor A0 │              │ Python Steuerlogik        │
  │ Tank-Sensor        A1  │── USB ───────│ Flask Dashboard + REST    │
  │ Servo / Pumpe      D9  │   seriell    │ SQLite Historie           │
  │  (alternativ: MQTT     │   (JSON)     │                           │
  │   per Ethernet Shield) │              └───────────┬──────────────┘
  └────────────────────────┘                          │
                                          Handy / Tablet / PC (Browser)
```

1. **Messen** — Der Arduino liest alle 500 ms Bodenfeuchte + Tankstand und sendet die Rohwerte als JSON (`{"erde":650,"tank":300,"pump":false}`).
2. **Entscheiden** — Der Pi prüft eine **3-stufige Logik**, bevor er gießt:
   - Ist die festgelegte **Wartezeit seit der letzten Nassphase** abgelaufen?
   - Ist die **Erde jetzt wirklich trocken** (`erde > Schwellwert`)?
   - Ist **Wasser im Tank** (sonst Trockenlaufschutz + Alarm)?
3. **Handeln** — Sind alle Bedingungen erfüllt, sendet der Pi `PUMP_ON`, der Arduino aktiviert die Pumpe für die berechnete Dauer (`ml pro Zyklus ÷ ml pro Sekunde`). *Im Prototyp wird die Pumpe durch einen Servo dargestellt.*
4. **Anzeigen** — Das Dashboard aktualisiert sich alle 2 s: Ampelstatus, Tank-Restmenge, Alarme und Bewässerungs-Historie.

---

## Die Logik dahinter

Der zentrale Teil sitzt in der **Steuerlogik** auf dem Raspberry Pi ([`raspberry_pi/controller.py`](raspberry_pi/controller.py)). Sie macht aus den verfügbaren Sensoren ein System, das nicht nur misst, sondern Zustände über die Zeit einordnet:

#### Der Wasserstand wird **berechnet, nicht gemessen**
Ein Füllstandsensor wäre teuer und fehleranfällig. Stattdessen liefert ein einfacher Feuchtesensor einen **analogen Rohwert**, aus dem FreshPlantia den logischen Zustand *Wasser da / nicht da* ableitet. Die tatsächliche Restmenge führt das System als nachvollziehbare Schätzung **buchhalterisch**:

```
Restmenge (ml) = Tankvolumen − (verbrauchte Gießzyklen × ml pro Zyklus)
```

Nach einer erkannten Leerphase signalisiert wieder vorhandenes Wasser das **Nachfüllen**. Das System setzt den Zähler zurück und rechnet ab der festgelegten Tankkapazität weiter. Es misst also keinen exakten Füllstand in Millilitern, sondern führt einen klar dokumentierten Verbrauchsstand.

#### Das System unterscheidet *„ich war's"* von *„zusätzliches Wasser ist angekommen"*
Steigt die Bodenfeuchte (trocken → feucht), prüft die Logik: **Habe ich gerade selbst gepumpt** (innerhalb der letzten 60 s)? 
- **Ja** → die Nassphase war *systemverursacht*.
- **Nein** → Wasser ist von außen hinzugekommen, zum Beispiel durch manuelles Gießen oder Regen. Die Ursache muss das System nicht genauer kennen. Die Phase wird als **`extern`** markiert und das eingestellte Bewässerungsintervall beginnt neu.

→ *Das System gießt nicht doppelt: Nach externem Wasser wartet es erst wieder das vollständige eingestellte Intervall ab.*

#### Wirkungskontrolle und Warnung statt blindem Vertrauen
Nach jedem Pumpvorgang **beobachtet** das System, ob die Feuchte wirklich steigt. Bleibt der Boden 30 s nach dem Gießen weiterhin trocken, schließt es daraus: *Pumpe lief, aber es kam kein Wasser an → Tank vermutlich leer* — und warnt den Nutzer gezielt im Dashboard. Meldet der Tank-Sensor einen leeren Tank, erscheint ebenfalls eine Warnung und die Pumpe bleibt gesperrt. Die Pumpe wird also überwacht, nicht nur angesteuert.

#### Mindestwartezeit plus trockene Erde statt stumpfem Timer
Gegossen wird **nur**, wenn **alle drei** Bedingungen gleichzeitig erfüllt sind:
1. Die festgelegte **Wartezeit seit der letzten Nassphase** ist abgelaufen,
2. die Erde ist **wirklich trocken** (Messwert über Schwellwert),
3. **Wasser ist im Tank** (sonst Sperre + Alarm — Trockenlaufschutz).

#### Entprellte Nassphasen
Zwei Nassphasen innerhalb von **2 Stunden** werden zu einer zusammengefasst (Cooldown), damit Sensorrauschen keine Phantom-Ereignisse in die Historie schreibt.

#### Zwei Transportwege, **eine** Logik
Die Steuerlogik ist von der Übertragung entkoppelt: Derselbe Code läuft über **USB-Seriell (JSON)** *oder* **MQTT** — umschaltbar per Konfiguration, ohne eine Zeile Logik anzufassen.

---

## Weitere Features

- **Pflanzenprofile (CRUD)** — pro Pflanze eigene Schwellwerte, Intervall, Wassermenge, Tankvolumen
- **Urlaubsrechner** — schätzt den Wasserbedarf für eine geplante Abwesenheit
- **Live-Dashboard** mit Ampel-Status, das sich alle 2 s aktualisiert
- **Warnungen** — leerer Tank oder ein Gießversuch ohne Feuchteanstieg werden sichtbar gemeldet; die Pumpe wird zum Schutz gesperrt
- **Demo-Modus** — Bewässerung erst nach manueller Bestätigung (ideal für Präsentationen)
- **Simulationsmodus** — das gesamte Dashboard läuft **ohne Hardware** (siehe unten)

---

## Selbst ausprobieren (ohne Hardware)

Dank des eingebauten **Simulationsmodus** läuft das komplette Dashboard mit künstlich erzeugten Sensorwerten — kein Arduino nötig:

```bash
cd raspberry_pi
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py --sim
```

Dann im Browser öffnen: **http://localhost:5001**

> Das Dashboard oben läuft im Simulationsmodus — die Sensorwerte werden vom Pi selbst erzeugt.

---

## Hardware-Aufbau

<div align="center">
<img src="assets/hardware/aufbau.jpeg" width="600" alt="Prototyp-Aufbau">
<br><em>Realer Prototyp: Arduino Uno (USB am Laptop/Pi), Breadboard, kapazitiver Bodenfeuchtesensor im Wasserglas, Servo als Pumpen-Aktor.</em>
</div>

**Komponenten:** Arduino Uno · kapazitiver Bodenfeuchtesensor · Tank-/Feuchtesensor · Servo (Pumpen-Aktor) · (optional) Ethernet Shield W5100 für MQTT · Raspberry Pi.

Vollständige Verkabelung, Pinbelegung und Inbetriebnahme: **[SETUP.md](SETUP.md)**
Erklärung aller Parameter und der Bewässerungslogik: **[WALKTHROUGH.md](WALKTHROUGH.md)**

### Stand des Prototyps

Funktionsfähig und so präsentiert ist die **gesamte Elektronik und Software**: Sensorik, Steuerlogik, Dashboard und die Kommunikation Arduino ↔ Pi. Der Prototyp läuft mit einem **normalen Topf und externem Tank**. Statt einer echten Pumpe steuert das System einen **Servo** als Aktor an — die Logik (wann und wie lange gegossen wird) ist identisch, nur das letzte mechanische Glied ist ein Platzhalter.

### Konzept: Doppeltopf-Prinzip

Als mechanischer Staunässeschutz war ein **Doppeltopf** vorgesehen: Innentopf über einem Luftspalt, überschüssiges Wasser fällt zurück in den Tank — die Wurzeln stehen nie im Wasser. Dieser Teil blieb **Konzept** (nicht 3D-gedruckt); der Aufbau funktioniert aber auch mit normalem Topf und externem Tank. Querschnitt des Konzepts: [`docs/A6_doppeltopf_querschnitt.svg`](docs/A6_doppeltopf_querschnitt.svg).

---

## Mein Anteil am Projekt

FreshPlantia entstand als **Teamprojekt (4 Personen)** im Lernfeld *Cyber-physische Systeme*, mit aufgeteilten Rollen für Technik, Gehäuse/Design, Business und Dokumentation.

Mein Verantwortungsbereich war die **gesamte technische Umsetzung** — von der Hardware-Ansteuerung bis zur Weboberfläche:

- **Arduino-Firmware** in C++ für Sensorik und Pumpen-/Servo-Steuerung
- **Kommunikationsprotokoll** Arduino ↔ Pi per **USB-Seriell (JSON)** sowie alternativ per **MQTT** mit Ethernet Shield
- **Steuerlogik** auf dem Raspberry Pi: Bewässerungsentscheidung, Trockenlaufschutz, Nassphasen- und Nachfüll-Erkennung
- **Flask-Web-Dashboard** inklusive REST-API
- **SQLite-Datenbank** für Messungen, Pflanzenprofile, Alarme und Historie

Der gesamte Code in diesem Repository (`arduino/` und `raspberry_pi/`) stammt von mir.

---

## Projektstruktur

```
arduino/        Arduino-Firmware (C++) — Sensorik, Pumpe, Serial/MQTT
raspberry_pi/   Flask-Dashboard, Steuerlogik (controller.py), SQLite (db.py)
docs/           Technische Doku A1–A9 (Spezifikation, Zielgruppe, Design, 3D-Druck …)
SETUP.md        Verkabelung & Inbetriebnahme
WALKTHROUGH.md  Parameter & Bewässerungslogik im Detail
assets/         Screenshots & Fotos
```

---

## Technologie-Stack

| Schicht | Technologie |
|---|---|
| Firmware | Arduino (C++), ArduinoJson, Servo |
| Kommunikation | USB-Seriell (JSON) · MQTT (PubSubClient / paho-mqtt) |
| Backend / Logik | Python, Flask, REST-API |
| Datenhaltung | SQLite |
| Frontend | HTML/CSS/JS (responsives Single-Page-Dashboard) |

---

## Roadmap

- **v2 Datenmodell**: mehrere Pflanzen pro Tank, eigener Sensor pro Pflanze (FK-Schema in [WALKTHROUGH.md](WALKTHROUGH.md))
- WLAN-Node per ESP32 statt USB
- Adaptive Dosis-Regelung & Klimasensoren (Temperatur, Licht)

---

## Lizenz

[MIT](LICENSE) — frei nutzbar und erweiterbar.
