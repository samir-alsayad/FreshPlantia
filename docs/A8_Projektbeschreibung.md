# A8 — Projektbeschreibung: FreshPlantia

**Intelligentes cyber-physisches Pflanzenbewässerungssystem**

Stand: Mai 2026 · Schulprojekt LF5 — Cyberphysische Systeme

---

## 1. Projektüberblick

FreshPlantia ist ein **cyber-physisches System (CPS)** zur automatischen, bedarfsgerechten Bewässerung von Zimmerpflanzen. Es kombiniert **Sensorik, Mikrocontroller, Software und 3D-gedruckte Bauteile** zu einem geschlossenen Wasserkreislauf, der Pflanzen in Schulen, Büros oder Privathaushalten optimal versorgt — ohne dass jemand ans Gießen denken muss.

Das System besteht aus einem **Topf-Node** (Arduino Uno) und einer **zentralen Steuereinheit** (Raspberry Pi), die per USB miteinander kommunizieren.

---

## 2. Problemstellung

Viele Menschen — Lehrer, Büroangestellte, Hobbygärtner — haben dasselbe Problem:

- Pflanzen **vertrocknen** oder werden **übergossen**
- Der **Pflegeaufwand** ist im Alltag schwer einzuplanen
- In **Ferien oder bei Abwesenheit** fehlt die Versorgung komplett
- **Wasserverschwendung** durch falsches Gießen

**Fazit:** Es fehlt eine einfache, zuverlässige und bezahlbare Automatisierung.

---

## 3. Lösung — Was macht FreshPlantia?

FreshPlantia löst diese Probleme durch einen **intelligenten, geschlossenen Bewässerungskreislauf**:

| Problem | Lösung |
|---|---|
| Vergessen zu gießen | Automatische Bodenfeuchte-Messung + Gießautomatik |
| Übergießen / Staunässe | Mechanischer Doppeltopf mit Drainage + Luftspalt |
| Keine Zeit für Kontrolle | Live-Dashboard (PC, Tablet, Handy) mit Ampelsystem |
| Wasserverschwendung | Gießen nur bei Bedarf |
| Abwesenheit / Urlaub | Läuft autark, Alarm bei leerem Tank |

---

## 4. Systemarchitektur

### 4.1 Grobstruktur

```
Zentrale (Raspberry Pi)           Topf-Node (Arduino Uno)
┌─────────────────────┐           ┌──────────────────────┐
│ Node-RED Dashboard   │◄── USB ──►│ Bodenfeuchtesensor    │
│ SQLite Historie      │  seriell  │ Relais + Pumpe        │
│ Python Serial Bridge │           │ 3D-gedrucktes Gehäuse │
└──────┬──────────────┘           └──────────────────────┘
       │
       └── Handy / Tablet / PC (Browser im selben Netzwerk)
```

### 4.2 Datenfluss

1. **Messung:** Alle 60 s misst der Arduino die Bodenfeuchte
2. **Übertragung:** Werte werden per USB-Seriell an den Raspberry Pi gesendet
3. **Entscheidung:** Python-Skript / Node-RED prüft Schwellwerte und sendet Gießbefehl
4. **Aktion:** Arduino schaltet Relais → Pumpe fördert Wasser
5. **Anzeige:** Dashboard zeigt Status, Historie und Alarme

### 4.3 Seriell-Protokoll (Arduino ↔ Pi)

| Nachricht | Richtung | Inhalt |
|---|---|---|
| `MOISTURE:<wert>` | Arduino → Pi | Bodenfeuchte in % |
| `STATUS:online` | Arduino → Pi | Heartbeat |
| `WATER:<sekunden>` | Pi → Arduino | Pumpdauer in Sekunden |

---

## 5. Hardware-Komponenten

### 5.1 Zentrale (vorhanden)

| Komponente | Typ | Zweck |
|---|---|---|
| Raspberry Pi | vorhanden | Steuerung + Dashboard + Logik |
| microSD | vorhanden | OS + Daten |
| Netzteil | vorhanden | Stromversorgung |
| USB-Kabel | vorhanden | Verbindung zu Arduino |

### 5.2 Topf-Node (vorhanden + zu kaufen)

| Komponente | Typ | Status |
|---|---|---|
| Mikrocontroller | Arduino Uno | vorhanden |
| Bodenfeuchtesensor | Kapazitiv v1.2 | vorhanden |
| Relais-Modul | 1-Kanal 5 V opto-isoliert | vorhanden |
| Breadboard + Jumper-Kabel | — | vorhanden |
| Mini-Pumpe | 5 V DC Tauchpumpe | **zu kaufen** |
| Silikonschlauch | Ø 6 mm, 1 m | **zu kaufen** |

---

## 6. Software-Stack

| Schicht | Technologie |
|---|---|
| Betriebssystem (Pi) | Raspberry Pi OS Lite 64-bit |
| Serielle Brücke | Python (pyserial) |
| Logik & Dashboard | Node-RED + node-red-dashboard |
| Datenbank | SQLite (Historie) |
| Arduino-Firmware | Arduino Framework (C++) |

---

## 7. Das Doppeltopf-Prinzip (Mechanische Sicherheit)

Der **Innentopf** (mit Erde und Pflanze) hängt am Gehäusedeckel. Darunter liegt ein **Luftspalt**, dann der **Wassertank** — dieser ist gleichzeitig Reservoir und Auffangbecken.

**Kernprinzip:** Überschüssiges Wasser sickert durch die Erde, ein Geotextil und Drainagelöcher, fällt durch den Luftspalt zurück in den Tank. Die Wurzeln stehen **niemals** im Wasser — Staunässe ist mechanisch ausgeschlossen.

**Vorteil:** Keine komplexe Software-Logik nötig, um Überwässerung zu verhindern. Die Mechanik schützt die Pflanze, die Software optimiert die Versorgung.

---

## 8. Bedienung & Benutzeroberfläche

### 8.1 Dashboard (Node-RED, responsiv)

- **Ampelsystem:**
  - Grün: Bodenfeuchte optimal (30–70 %)
  - Gelb: Bald gießen (15–30 %)
  - Rot: Kritisch trocken (< 15 %)
- Bewässerungs-Historie (Zeitstrahl)
- Alarm bei leerem Tank oder Node offline

### 8.2 Zugriffsmöglichkeiten

| Gerät | Zugang |
|---|---|
| Handy / Tablet | Browser im selben Netzwerk |
| PC / Laptop | Browser |

---

## 9. Sicherheitskonzept

| Risiko | Maßnahme |
|---|---|
| Node offline | Heartbeat-Überwachung (Timeout) |
| Überflutung | Maximale Pumpzeit hart begrenzt (10 s) |
| Stromausfall | Arduino bootet und reconnectet automatisch |
| Feuchtigkeit auf Elektronik | Gehäuse, Kabel nach unten geführt |
| Kurzschluss | Opto-isoliertes Relais, galvanische Trennung |

---

## 10. Alleinstellungsmerkmal (USP)

| Kriterium | FreshPlantia | Markt-Vergleich |
|---|---|---|
| Mechanischer Staunässe-Schutz | Doppeltopf mit Luftspalt | meist nur Software |
| Offline-fähig | kein Internet nötig | oft Cloud-Zwang |
| Kostengünstig | Open Source + vorhandene Hardware | ab 100 € pro Topf |
| Bildungsgeeignet | sichtbar, lernbar, erweiterbar | Blackbox-Systeme |
| Arduino + Raspberry Pi | verteiltes CPS-System | meist nur eine Platine |

---

## 11. Zielgruppe

| Primär | Sekundär |
|---|---|
| Schulen & Kindergärten (Klassenzimmer-Pflanzen) | Hobbygärtner |
| Büros & öffentliche Einrichtungen | Urban-Gardening-Projekte |

---

## 12. Team & Rollen (5 Personen)

| Rolle | Verantwortungsbereich |
|---|---|
| **Arduino & Sensorik** | Arduino-Firmware, serielles Protokoll, Sensor-Ansteuerung, Relais-Logik |
| **Raspberry Pi & Dashboard** | Node-RED, Python Serial Bridge, Dashboard-Gestaltung, Datenbank |
| **3D-Druck & Gehäuse** | CAD-Konstruktion, Doppeltopf-Design, Druck & Test |
| **Business & Marketing** | Marktanalyse, USP, Kalkulation, Pitch |
| **Dokumentation & Tests** | Projektdoku, Testprotokolle, Präsentation, Video |

---

## 13. Roadmap & Ausblick

| Phase | Meilenstein |
|---|---|
| **Phase 1** (aktuell) | Prototyp mit 1 Topf, Basis-Dashboard, USB-Kommunikation |
| **Phase 2** | Mehrere Töpfe, WLAN (ESP32), adaptive Dosis-Regelung |
| **Phase 3** | Batteriebetrieb, Klima-Sensoren (DHT22, BH1750), Smart-Home-Integration |
| **Vision** | Produktlinie für Schulen, Open-Source-Community, DIY-Kits |

---

## 14. Fazit

FreshPlantia vereint **physikalische Sicherheit** (Doppeltopf-Drainage) mit **sensorgestützter Steuerung** (Bodenfeuchtemessung) und einem **einfachen, robusten Kommunikationsweg** zwischen Arduino und Raspberry Pi per USB.

> *Mechanik schützt die Pflanze. Software optimiert die Versorgung. Dashboard zeigt alles auf einen Blick. Genau so soll ein gutes cyber-physisches System gebaut sein.*

---

*Dokument: A8 — Projektbeschreibung · FreshPlantia*
