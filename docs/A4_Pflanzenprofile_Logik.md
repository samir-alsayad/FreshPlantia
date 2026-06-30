# A4 — Pflanzenprofile & Bewässerungslogik

**Kernfrage:** Wie schätzt FreshPlantia den Zustand unterschiedlicher Pflanzenarten richtig ein, ohne sie durch Über- oder Unterbewässerung zu schädigen?

---

## 1. Grundprinzip: Drei Schichten

```
 ┌─────────────────────────────────────────────┐
 │ 1. Pflanzen-Profil (pro Pflanzenart)        │  ← „Was ist gesund?“
 │    min %, ziel %, max %, Dosis, Pause       │
 └─────────────────────────────────────────────┘
                     ↓
 ┌─────────────────────────────────────────────┐
 │ 2. Sensor-Kalibrierung (pro Topf)           │  ← „Was zeigt der Sensor?“
 │    trocken-Rohwert ↔ nass-Rohwert → %       │
 └─────────────────────────────────────────────┘
                     ↓
 ┌─────────────────────────────────────────────┐
 │ 3. Harte Sicherheits-Grenzen (global)       │  ← „Was darf NIE passieren?“
 │    max. Pumpzeit, min. Gießpause, max. Tag  │
 └─────────────────────────────────────────────┘
```

Die Pflanze ist nur **gut versorgt**, wenn alle drei Schichten zusammenpassen.

---

## 2. Pflanzen-Profil: Datenstruktur

Jede Pflanzenart hat einen Datensatz in der Pi-Datenbank:

| Feld | Beispiel „Basilikum“ | Beispiel „Kaktus“ | Beschreibung |
|---|---|---|---|
| `name` | Basilikum | Kaktus | Pflanzenname |
| `moisture_min_%` | 50 | 10 | Gießen wenn Feuchte darunter |
| `moisture_target_%` | 65 | 20 | Ziel nach Gießen |
| `moisture_max_%` | 80 | 30 | Warnung ab hier (Wurzelfäule) |
| `water_dose_ml` | 50 | 20 | Wassermenge pro Gießvorgang |
| `min_pause_hours` | 6 | 240 (10 Tage) | Mindestpause zwischen Gießen |
| `preferred_light` | hell | vollsonne | für V2: Lichtsensor-Hinweis |
| `notes` | Blätter nicht nass | Winterruhe beachten | Hinweise für Nutzer |

**Beispiel-Profile im Startdatensatz:**

| Pflanze | min % | target % | max % | Pause |
|---|---|---|---|---|
| Kaktus / Sukkulente | 10 | 20 | 30 | 10 Tage |
| Aloe Vera | 15 | 25 | 35 | 7 Tage |
| Zimmerpalme | 30 | 50 | 70 | 3 Tage |
| Monstera | 35 | 55 | 70 | 4 Tage |
| Basilikum / Kräuter | 50 | 65 | 80 | 6 h |
| Farn | 55 | 70 | 85 | 12 h |
| Orchidee | 25 | 40 | 60 | 7 Tage |
| **Custom** | frei | frei | frei | frei |

Nutzer kann im Dashboard aus Liste wählen oder eigenes Profil anlegen.

---

## 3. Sensor-Kalibrierung: Warum „50 %“ nicht überall gleich ist

Ein kapazitiver Feuchtesensor liefert **Rohwerte (ADC 0–4095)**, keine Prozente. Der Wert hängt ab von:

- Boden-Typ (Kokoserde vs. Blumenerde vs. Substrat)
- Topf-Größe und Sensor-Einstecktiefe
- Exemplar-Toleranz des Sensors

**Einmalige Kalibrierung pro Topf beim Einrichten:**

1. Schritt 1: Sensor **in trockene Luft halten** → Dashboard-Button „Trocken kalibrieren“ → speichert `raw_dry`
2. Schritt 2: Sensor **in Wasser tauchen** → Dashboard-Button „Nass kalibrieren“ → speichert `raw_wet`
3. Pi rechnet live:
   ```
   feuchte_% = (raw_dry - raw_live) / (raw_dry - raw_wet) * 100
   ```

Erst jetzt sind 50 % bei Topf A und 50 % bei Topf B wirklich vergleichbar.

---

## 4. Gieß-Algorithmus (Pseudocode, läuft auf dem Pi)

```
alle 60 Sekunden für jeden Topf:

    feuchte = kalibriere(sensor_rohwert, topf.kalibrierung)
    profil  = topf.pflanzen_profil

    # --- Regel 1: unter Minimum?
    wenn feuchte < profil.moisture_min_%:

        # --- Regel 2: Pause eingehalten?
        wenn (jetzt - topf.letztes_gieszen) < profil.min_pause_hours:
            ueberspringen("zu kurz nach letzter Bewässerung")
            weiter

        # --- Regel 3: Tank voll?
        wenn topf.fuellstand_% < 10:
            alarm("Tank leer")
            weiter

        # --- Regel 4: Harte Sicherheitsgrenze heute?
        wenn topf.wassermenge_heute >= MAX_ML_PRO_TAG:
            alarm("Tagesmaximum erreicht")
            weiter

        # --- Puls-Bewässerung statt Schwall
        fuer runde in 1..3:
            pumpe_an(dosis = profil.water_dose_ml / 3)
            warte(10 minuten)             # Wasser einziehen lassen
            neue_feuchte = messen()
            wenn neue_feuchte >= profil.moisture_target_%:
                stopp
        topf.letztes_gieszen = jetzt

    # --- Regel 5: über Maximum?
    wenn feuchte > profil.moisture_max_%:
        alarm("zu nass – Wurzelfäule-Gefahr, nicht gießen")
```

**Warum Puls-Bewässerung?**
Erde nimmt Wasser langsam auf. Würde man die ganze Dosis auf einmal kippen, läuft Wasser durch Topf-Unterseite, Sensor bleibt weiter „trocken“, System pumpt nach → überschwemmt. Pulse + Wartezeit + Nachmessen verhindert das.

---

## 5. Harte Sicherheits-Grenzen (profil-unabhängig)

Damit ein falsch gewähltes Profil keinen Schaden anrichtet, schneidet der Pi **immer** hart ab:

| Grenze | Wert | Zweck |
|---|---|---|
| Max. Pumpzeit pro Zyklus | 10 s | verhindert Dauer-Pumpen bei Sensor-Defekt |
| Min. Pause zwischen Gießvorgängen | 30 min | verhindert Dauer-Gießen bei Bug |
| Max. Wassermenge pro Tag & Topf | 300 ml | verhindert Überschwemmung |
| Sensor-Plausibilität | 0 % und 100 % für > 5 min = Fehler | erkennt defekte / abgezogene Sensoren |
| Watchdog | Node 10 min stumm → Pumpe gesperrt | verhindert autonomes Amoklaufen |

**Diese Grenzen greifen IMMER — auch wenn ein Nutzer aus Versehen „Kaktus“ auf den Farn setzt.**

---

## 6. Benutzerfluss (Dashboard)

1. **Neuen Topf anlegen:** Name vergeben („Küchenfenster“, „Büro links“).
2. **Pflanze auswählen:** Dropdown mit Profilen (oder „Custom“).
3. **Sensor kalibrieren:** 2 Buttons (trocken / nass).
4. **Aktivieren:** Ampel grün/gelb/rot zeigt Zustand live.
5. **Optional:** Profil-Werte anpassen, Historie ansehen, manuelles Gießen.

---

## 7. Adaptives Lernen (V2, optional)

Das Pi-System protokolliert:
- Wie schnell trocknet Topf X? (Zeit von target → min)
- Wird häufig manuell nachgegossen? → Profil zu konservativ
- Wird häufig Alarm „zu nass“ ausgelöst? → Profil zu feucht

**Vorschlag in V2:** Nach 30 Tagen schlägt das System Feineinstellungen des Profils vor. Nutzer bestätigt.

---

## 8. Antwort auf die Prüfungsfrage (1-Satz-Version)

> FreshPlantia nutzt **vom Nutzer zugewiesene Pflanzen-Profile** mit individuellen Feuchte-Schwellwerten, kombiniert mit **topf-spezifischer Sensor-Kalibrierung** und **harten, profil-unabhängigen Sicherheitsgrenzen** — so wird jede Pflanze bedarfsgerecht versorgt, ohne sie durch Über- oder Unterbewässerung zu schädigen.
