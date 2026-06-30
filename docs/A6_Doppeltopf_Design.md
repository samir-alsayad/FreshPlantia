# A6 — Doppeltopf-Design (Anti-Staunässe)

**Architektur-Entscheidung:** Mechanische Sicherheit gegen Über­bewässerung statt komplexer Software-Logik.

---

## 1. Aufbau (geschlossener Kreislauf, EIN Tank, Gehäuse-integriert)

![Doppeltopf-Querschnitt](A6_doppeltopf_querschnitt.svg)

```
   ┌─ FreshPlantia-Gehäuse ─────────────────────┐
   │                       🌱                    │
   │                        │                    │
   │   ┌────────────────────┼─────────────────┐  │ ← Topf hängt am
   │   │ ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ │ ◄┼── Gehäusedeckel
   │   │ ░░░░░░░░░ Erde ░░░░░░░░░░░░░░░░░░░ │  │   (Last NICHT
   │   │ ░░░░░░ ⌷ Bodenfeuchte ░░░░░░░░░░░░ │  │    am Tank)
   │   │ ▓▓▓▓▓▓▓▓ Geotextil ▓▓▓▓▓▓▓▓▓▓▓▓▓▓ │  ║
   │   └─o──o──o──o──o──o──o──o────────────┘  ║ ◄ Schlauch außen
   │      ↓  ↓  ↓  ↓  Drainage                  ║   am Topf hoch,
   │                                             ║   tritt durch
   │              LUFTSPALT                      ║   Topfwand (oben)
   │         (Tropfen fallen frei)               ║
   │                                             ║
   │   ┌────────────────────────────────────┐   ║
   │   │ ≈≈≈≈≈≈≈ Wasser ≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈ │   ║
   │   │ ≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈ │   ║
   │   │    ┌─────────┐                     │   ║
   │   │    │ Pumpe   ├═════════════════════════╝
   │   │    │ +Sieb   │                     │
   │   │    └─────────┘                     │
   │   └─△───────────────△──────────△───△──┘   ← Tank schwebt frei
   │     │               │          │   │       auf 4 Wägezellen
   │   ══╧═══════════════╧══════════╧═══╧═════
   │                Gehäuseboden
   └─────────────────────────────────────────────┘
```

**Prinzip:**
- **Ein einziger Tank** ist gleichzeitig Wasservorrat **und** Auffangbecken.
- **Topf hängt am Gehäusedeckel** — seine Last (Erde + Pflanze) geht ins Gehäuse, NICHT auf den Tank.
- **Tank schwebt frei auf 4 Wägezellen** zwischen Gehäuseboden und Tankboden — wiegt nur sich selbst + Wasser + zukünftige Tropfen.
- Pumpe (im Tank) fördert Wasser durch den Schlauch nach oben, der durch die Topfwand tritt und auf die Erde tropft.
- Überschuss sickert durch Geotextil und Drainagelöcher → fällt durch Luftspalt → zurück in den Tank.
- Geschlossener Kreislauf, nichts geht verloren.

### Warum die mechanische Trennung wichtig ist

Weil Topf-Last und Tank-Last entkoppelt sind, misst die Wägezelle **ausschließlich Wasser**. Pflanzenwachstum, Erdfeuchte, Wurzelmasse — alles irrelevant für die Messung. Tarieren erfolgt einmal beim Aufbau (leerer Tank + Pumpe + Schlauch = 0 g), danach gilt: **1 g = 1 ml Wasser**.

### Kritische Geometrie-Bedingung

Der **Topfboden mit den Drainagelöchern muss IMMER über dem maximalen Wasserstand** liegen. Sonst stünden die Löcher im Wasser und Wasser könnte zurück in die Erde steigen — exakt die Staunässe, die wir vermeiden wollen.

→ Wägezelle löst Alarm aus, wenn Tankgewicht > definiertes Maximum (= max. Wasserstand erreicht).

### Mechanische Anforderungen ans Gehäuse

| Anforderung | Grund |
|---|---|
| Topf-Auflagering im Gehäusedeckel trägt ~3 kg (feuchte Erde + Pflanze + Topf) | Topf-Last darf NIE auf Tank |
| Schlauch + Pumpenkabel mit großzügiger Schlaufe (Slack) | starre Verbindung würde Wägezelle verfälschen |
| Tank seitlich nicht geklemmt, mind. 5 mm Spiel zur Gehäusewand | Reibung verfälscht Wägung |
| Tank entnehmbar (Deckel oder Klappe) | für Reinigung & Wasserwechsel |

### Schutz vor Erde im Wasser

| Maßnahme | Zweck |
|---|---|
| Geotextil/Vlies im Innentopf-Boden | hält 95 % der Erde im Topf |
| Sieb auf Pumpen-Ansaug | fängt Restpartikel ab |
| Tank opak (dunkles 3D-Druck-Material) | verhindert Algenwachstum |
| Wasser-Wechsel-Erinnerung im Dashboard alle 2–4 Wochen | verhindert Salzanreicherung |

---

## 2. Was das System dadurch NICHT mehr braucht

| Vorher (komplex) | Jetzt (einfach) |
|---|---|
| Pulse-Bewässerung mit 3 Runden | 1× kurz pumpen reicht |
| Pflanzen-Profil pro Art mit min/max/Pause | 2 Klassen: „normal“ / „durstig“ |
| Externe API (Perenual) | nicht nötig |
| Genaue Sensor-Kalibrierung | grobe Kalibrierung reicht |

---

## 3. Die zwei Sensoren — neue Rolle

| Sensor | Position | Funktion |
|---|---|---|
| Bodenfeuchte (kapazitiv) | im Innentopf | „Soll ich gießen?” |
| Wägezelle (4× HX711) | unter dem Tank | „Wie viel Wasser ist drin? Wie viel hat die Pflanze aufgenommen?” |

### Feedback-Schleife (ohne API, ohne Profil)

Im geschlossenen Kreislauf wird gemessen, **wie viel vom gepumpten Wasser zurück in den Tank tropft**:

```
Boden trocken?  →  Tankstand_vorher messen
                    ↓
                Pumpe Standarddosis (z. B. 50 ml)
                    ↓
                Warte 30 Minuten (Erde + Drainage)
                    ↓
                Tankstand_nachher messen
                    ↓
verbraucht_ml = Tankstand_vorher − Tankstand_nachher

  hoch  (≈ Dosis)  →  Pflanze hatte Durst, Dosis ggf. erhöhen
  mittel           →  Dosis passt
  niedrig (≈ 0)    →  Erde war satt, Dosis nächstes Mal verkleinern
```

Das System **lernt selbst**, wie viel die jeweilige Pflanze braucht — ohne dass jemand ihre Art kennen muss.

---

## 4. Vereinfachte Logik (ersetzt A4 §4)

```
alle 60 Sekunden je Topf:

    wenn bodenfeuchte < 30 %  UND  letzte_giesung > 6h her:
        wenn tank_wasserstand < 10 %:
            alarm("Tank fast leer — bitte nachfüllen")
        sonst:
            tank_vorher = tank_wasserstand
            pumpe(dosis_ml = topf.aktuelle_dosis)
            warte 30 min
            verbraucht = tank_vorher − tank_wasserstand
            passe topf.aktuelle_dosis nach verbraucht an

    harte Sicherheitsgrenzen bleiben (max 10s pumpen, max 300ml/Tag)
```

---

## 5. Zielgruppe (geschärft)

| Geeignet | Nicht geeignet |
|---|---|
| Zimmerpflanzen (Monstera, Ficus, Drachenbaum) | Sukkulenten, Kakteen |
| Küchenkräuter (Basilikum, Petersilie) | Wüstenpflanzen |
| Farne, Calathea, Einblatt | (Eigene Trockenphase nötig) |

**Marketing-Wirkung:** „FreshPlantia — für die Pflanzen, die Sie wirklich zu Hause haben.“

---

## 6. Konsequenzen für die anderen Dokumente

| Dokument | Änderung |
|---|---|
| A2 Spezifikation | Variante A (Pumpe + Reservoir pro Topf) bleibt — aber Topf wird Doppeltopf |
| A3 Einkaufsliste | +3× Topf-in-Topf-System (3D-Druck oder gekauft) |
| A4 Pflanzenprofile | **stark vereinfacht** auf 2 Klassen statt 6 |
| A5 Plant-API | **nicht mehr nötig** für Kern-Funktion (kann optional bleiben für Pflege-Tipps) |

---

## 7. Cyber-physisches Argument bleibt erhalten

> FreshPlantia kombiniert **physikalische Sicherheit (Doppeltopf-Drainage)** mit **sensorgestützter Steuerung (Bodenfeuchte + Tankfüllstand)** und einer **adaptiven Dosis-Schleife**, die ohne externe Datenbank lernt, wie viel jede einzelne Pflanze braucht.

Mechanik schützt die Pflanze. Software optimiert die Versorgung. Genau so soll ein gutes cyber-physisches System gebaut sein.
