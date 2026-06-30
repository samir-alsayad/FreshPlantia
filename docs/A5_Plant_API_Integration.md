# A5 — Pflanzen-API-Integration (Option B)

**Idee:** FreshPlantia ist ein **cyber-physisches System** — Sensoren in der echten Welt + Steuerung + **Wissensbasis aus dem Internet**. Statt Profile selbst zu pflegen, holt der Pi sie live von einer öffentlichen Pflanzen-API.

---

## 1. Konzept-Flow

```
 Nutzer im Dashboard
      │
      │  „Neue Pflanze: Monstera deliciosa“
      ▼
 ┌──────────────────────────┐
 │  Raspberry Pi (Node-RED) │
 └──────────┬───────────────┘
            │ HTTPS-Anfrage
            ▼
 ┌──────────────────────────┐
 │  Perenual API            │
 │  (öffentliche DB)        │
 └──────────┬───────────────┘
            │ JSON: watering, sunlight, ...
            ▼
 ┌──────────────────────────┐
 │  Pi cacht Profil         │
 │  (SQLite, lokal)         │
 └──────────┬───────────────┘
            │  Schwellwerte
            ▼
 ┌──────────────────────────┐
 │  ESP32-Topf-Node         │
 │  steuert Pumpe           │
 └──────────────────────────┘
```

**Wichtig:** Nach einmaligem Abruf läuft das System auch offline weiter — die API ist nur die Wissensquelle, nicht Voraussetzung für den Betrieb.

---

## 2. Empfohlene API: Perenual

**Warum Perenual:**
- Aktiv gepflegt (Stand 2025)
- Speziell für Garten- und Zimmerpflanzen
- Liefert direkt **Bewässerungs-Klassifikation** („Frequent“ / „Average“ / „Minimum“ / „None“)
- **Kostenloser Free-Tier:** 100 Requests/Tag — für Schulprojekt mehr als genug
- Einfache REST-API, JSON-Antwort

**Endpunkte, die wir nutzen:**

| Endpunkt | Zweck |
|---|---|
| `GET /api/species-list?q=monstera` | Suche → Liste mit IDs |
| `GET /api/species/details/{id}` | Vollprofil: watering, sunlight, cycle, care_level |
| `GET /api/species-care-guide-list?species_id={id}` | Pflegehinweise (Text) |

**Beispiel-Antwort (gekürzt):**
```json
{
  "id": 1424,
  "common_name": "Monstera",
  "watering": "Average",
  "sunlight": ["part shade"],
  "cycle": "Perennial",
  "care_level": "Easy"
}
```

Der Pi mappt `watering` → konkrete Schwellwerte:

| Perenual `watering` | min % | target % | max % | Pause |
|---|---|---|---|---|
| `Minimum` (Sukkulenten) | 10 | 20 | 30 | 7 Tage |
| `Average` (die meisten Zimmerpfl.) | 35 | 55 | 70 | 3 Tage |
| `Frequent` (Kräuter, Farn) | 50 | 65 | 80 | 12 h |
| `None` | — | — | — | nie automatisch |

---

## 3. Bonus-API: Plant.id (Pflanze per Foto erkennen)

**Wow-Faktor für die Präsentation:**
Nutzer macht im Dashboard ein Foto vom Topf → Plant.id identifiziert die Art → Pi holt automatisch das Profil von Perenual.

| Eigenschaft | Wert |
|---|---|
| API | plant.id |
| Free-Tier | 100 Identifikationen/Monat |
| Input | Foto (Base64 oder Multipart) |
| Output | Liste wahrscheinlicher Arten + Confidence |

**Vorteil für das Projekt:** Das ist sichtbar „cyber-physisch“ — Kamera (Sensor) + Cloud-AI + Aktor (Pumpe).

---

## 4. Alternativen (kurz, transparent)

| API | Status | Eignung |
|---|---|---|
| **Perenual** | aktiv, frei | ✅ Hauptquelle |
| **Plant.id** | aktiv, frei (limitiert) | ✅ für Foto-Identifikation |
| **Trefle** | seit 2021 instabil/offline | ❌ nicht verlässlich |
| **OpenFarm** | community-getrieben, lückenhaft | ⚠️ als Backup |
| **iNaturalist** | nur Bestimmung, keine Pflege-Daten | ❌ falscher Use-Case |

---

## 5. Architektur-Auswirkung auf das System

| Schicht | Neu / Geändert |
|---|---|
| Pi: Netzwerk | **Client-Modus** ins Schul-WLAN nötig (statt nur AP) |
| Pi: Software | Node-RED-Flow „API-Lookup“ + Cache in SQLite |
| Pi: Sicherheit | API-Key in `.env`, **nicht** in Memory/Repo |
| Dashboard | Neue Maske: Pflanze suchen / Foto hochladen |
| Offline | System läuft weiter mit gecachten Profilen |

---

## 6. Cyber-physische Argumentation für die Bewertung

> FreshPlantia verbindet **Sensorik (Bodenfeuchte, Füllstand, optional Kamera)** mit **Aktorik (Pumpe)** über eine **lokale Steuerlogik (Pi)**, die ihr Domänen-Wissen aus einer **öffentlichen Cloud-API (Perenual)** bezieht und bei Bedarf eine **AI-basierte Bilderkennung (Plant.id)** zur Pflanzenidentifikation nutzt. Damit erfüllt das System die Kerneigenschaften eines cyber-physischen Systems: physische Wahrnehmung, vernetzte Wissensquellen, lokale Entscheidung, physische Aktion.

---

## 7. Offene Frage für Sir

1. **Nur Perenual** (Suche per Name) — schlank?
2. **Perenual + Plant.id** (Foto-Identifikation) — Wow-Faktor?
