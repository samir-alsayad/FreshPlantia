<div align="center">

# 🌱 FreshPlantia

**Intelligentes, cyber-physisches Pflanzenbewässerungssystem**

Arduino misst, Raspberry Pi entscheidet, das Dashboard zeigt alles auf einen Blick — Zimmerpflanzen bewässern sich selbst, bedarfsgerecht und ohne Cloud.

`Arduino (C++)` · `Raspberry Pi` · `Python / Flask` · `SQLite` · `Serial & MQTT`

</div>

---

## Was ist FreshPlantia?

FreshPlantia ist ein **cyber-physisches System (CPS)**: Hardware und Software bilden einen geschlossenen Regelkreis. Ein **Arduino Uno** misst die Bodenfeuchte und den Tankstand und steuert die Pumpe. Ein **Raspberry Pi** wertet die Werte aus, entscheidet nach einer mehrstufigen Logik, *wann* gegossen wird, speichert die Historie und stellt ein **Live-Web-Dashboard** bereit — erreichbar von Handy, Tablet oder PC im selben Netzwerk.

Das Ziel: Pflanzen in Schulen, Büros und Wohnungen vertrocknen nicht mehr und werden nicht übergossen — **ganz ohne Internet-Zwang**.

> **Das Resultat:** Einmal einrichten — danach füllst du nur noch den Tank nach, wenn das System dich dazu auffordert. Den Rest (messen, mitrechnen, entscheiden, warnen, gießen) übernimmt FreshPlantia.

<div align="center">
<img src="assets/screenshots/dashboard.png" width="800" alt="FreshPlantia Dashboard">
<br><em>Das Live-Dashboard: Pflanzenstatus, Tankstand, Bewässerungslogik und Urlaubsplanung.</em>
</div>

---

## Mein Anteil am Projekt

FreshPlantia entstand als **Teamprojekt (4 Personen)** im Lernfeld *Cyber-physische Systeme*, mit aufgeteilten Rollen (Technik, Gehäuse/Design, Business, Dokumentation).

Mein Verantwortungsbereich war die **gesamte technische Umsetzung** — von der Hardware-Ansteuerung bis zur Weboberfläche:

- **Arduino-Firmware** in C++ (Sensorik, Pumpen-/Servo-Steuerung)
- **Kommunikationsprotokoll** Arduino ↔ Pi — per **USB-Seriell (JSON)** und alternativ per **MQTT** (Ethernet Shield)
- **Steuerlogik** auf dem Raspberry Pi (mehrstufige Bewässerungsentscheidung, Trockenlaufschutz, Nassphasen-Erkennung)
- **Flask-Web-Dashboard** inkl. REST-API
- **SQLite-Datenbank** (Messungen, Pflanzenprofile, Alarme, Historie)

Der gesamte Code in diesem Repository (`arduino/` und `raspberry_pi/`) stammt von mir.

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

1. **Messen** — Der Arduino liest alle 500 ms Bodenfeuchte + Tankstand und sendet sie als JSON (`{"moisture":546,"tank":600,"pump":false}`).
2. **Entscheiden** — Der Pi prüft eine **3-stufige Logik**, bevor er gießt:
   - Ist das **Bewässerungsintervall** seit dem letzten Gießen abgelaufen?
   - Ist die **Erde wirklich trocken** (`moisture < Schwellwert`)?
   - Ist **Wasser im Tank** (sonst Trockenlaufschutz + Alarm)?
3. **Handeln** — Sind alle Bedingungen erfüllt, sendet der Pi `PUMP_ON`, der Arduino aktiviert die Pumpe für die berechnete Dauer (`ml pro Zyklus ÷ ml pro Sekunde`). *Im Prototyp wird die Pumpe durch einen Servo dargestellt.*
4. **Anzeigen** — Das Dashboard aktualisiert sich alle 2 s: Ampelstatus, Tank-Restmenge, Alarme und Bewässerungs-Historie.

---

## Technische Highlights — die Logik dahinter

Der spannende Teil steckt nicht in der Verkabelung, sondern in der **Steuerlogik** auf dem Raspberry Pi ([`raspberry_pi/controller.py`](raspberry_pi/controller.py)). Sie macht aus billigen Sensoren ein System, das *mitdenkt*:

#### Der Wasserstand wird **berechnet, nicht gemessen**
Ein Füllstandsensor wäre teuer und fehleranfällig. Stattdessen liefert ein simpler Sensor nur **eine binäre Info** — *Wasser da / nicht da*. Die tatsächliche Restmenge führt das System **buchhalterisch**:

```
Restmenge (ml) = Tankvolumen − (verbrauchte Gießzyklen × ml pro Zyklus)
```

Ein 2-€-Sensor liefert so eine **millilitergenaue Anzeige**. Meldet der Sensor nach einer Leerphase wieder Wasser, erkennt das System ein **Nachfüllen automatisch** und setzt den Zähler zurück.

#### Das System unterscheidet *„ich war's"* von *„jemand anderes war's"*
Steigt die Bodenfeuchte (trocken → feucht), prüft die Logik: **Habe ich gerade selbst gepumpt** (innerhalb der letzten 60 s)? 
- **Ja** → die Nassphase war *systemverursacht*.
- **Nein** → jemand hat von Hand gegossen oder es hat geregnet. Die Phase wird als **`extern`** markiert — und der nächste Gießzyklus **entfällt automatisch**, weil der Boden ja schon feucht ist.

→ *Das System gießt nie doppelt, nur weil ein Mensch ihm zuvorgekommen ist.*

#### Wirkungskontrolle statt blindem Vertrauen
Nach jedem Pumpvorgang **beobachtet** das System, ob die Feuchte wirklich steigt. Bleibt der Boden 30 s nach dem Gießen weiterhin trocken, schließt es daraus: *Pumpe lief, aber es kam kein Wasser an → Tank vermutlich leer* — und löst einen **gezielten Alarm** aus. Die Pumpe wird also überwacht, nicht nur angesteuert.

#### Mehrstufige Gießentscheidung statt stumpfem Timer
Gegossen wird **nur**, wenn **alle drei** Bedingungen gleichzeitig erfüllt sind:
1. Das **Bewässerungsintervall** seit dem letzten Gießen ist abgelaufen,
2. die Erde ist **wirklich trocken** (Messwert unter Schwellwert),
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
