# A7 — 3D-Druckteile (Prusa MK4)

**Drucker:** Prusa MK4 (Schule) · Bauvolumen: **250 × 210 × 220 mm**
**Materialien:** PETG (wasserkontakt), PLA (Elektronik), TPU (Dichtungen)

---

## 1. Druckteile-Liste pro Topf-Einheit

| # | Teil | Material | ca. Maße (mm) | Druckzeit | Druck-Hinweise |
|---|---|---|---|---|---|
| T1 | Wassertank (freistehend, Auflage auf Wägezelle) | PETG | Ø 160 × 180 H | 10–12 h | 3 Perimeter, 100 % Infill an Wänden, Boden 6 Layer; **kein Topf-Auflagerand** mehr nötig |
| T2 | Innentopf (mit Drainagelöchern + Auflagerand für Gehäuse-Deckel) | PETG | Ø 150 × 150 H | 8–10 h | Drainagelöcher Ø 4 mm im Boden, breiter Rand hängt im **Gehäuse-Deckel** (T8), nicht auf Tank |
| T3 | Schlauch-Tülle (durch Topfwand) | TPU 95A oder PETG | Ø 12 × 20 | 30 min | mit O-Ring-Nut für Wasserdichtheit |
| T4 | Pumpenhalter (klemmt am Tankboden) | PETG | 60 × 60 × 30 | 1 h | passgenau zur Funduino-Pumpe |
| T5 | Bodenfeuchte-Sensor-Klemme | PLA | 30 × 20 × 40 | 30 min | hält Sensor in fixer Tiefe in der Erde |
| T6 | **Tank-Sensor-Halter** (hält zweiten Feuchte-Sensor auf ~20 % Tankhöhe) | PLA | 30 × 20 × 40 | 30 min | Klemmt Sensor an Tankinnenwand; ersetzt Wägezellen-Trägerplatte — kein HX711 im Prototyp |
| T7 | Elektronik-Gehäuse (Arduino + Relais) | PLA | 100 × 60 × 40 | 2,5 h | Schraubdeckel, Kabeldurchführung, Lüftungsschlitze; kein HX711-Slot mehr nötig |
| **T8** | **Außengehäuse FreshPlantia** (trägt Topf oben, Tank+Wägezelle innen) | PLA | ca. 220 × 220 × 280 | 8–10 h | Deckel mit Topf-Auflagering, Boden mit Wägezellen-Schraubpunkten, Seitenklappe für Tank-Entnahme, Kabel-Durchführung |

**Druckzeit pro kompletter Topf-Einheit: ca. 30–38 h** (inkl. Außengehäuse T8)
→ T6 ist jetzt ein einfacher Sensor-Halter (30 min statt 1 h) — Wägezellen-Trägerplatte entfällt.
→ Bei 3 Töpfen + Pi-Gehäuse: **realistisch 5–7 Druckslots à 8 h.** Zeitlich planen!

---

## 2. Druckteile zentrale Einheit

| # | Teil | Material | Druckzeit |
|---|---|---|---|
| Z1 | Raspberry-Pi-Gehäuse | PLA | 3 h |
| Z2 | 7"-Display-Halterung / Standfuß | PLA | 4 h |

---

## 3. Material-Bedarf (geschätzt für 3 Töpfe + Zentrale)

| Material | Menge | Zweck |
|---|---|---|
| PETG (z. B. Prusament Jet Black) | ca. **800 g** | Tanks, Innentöpfe, Tüllen, Pumpenhalter |
| PLA (z. B. Prusament Galaxy Black) | ca. **900 g** | Sensor-Halter, Trägerplatten, Elektronik-Gehäuse, **Außengehäuse T8 (×3)**, Pi-Box, Display-Standfuß |
| TPU 95A (optional) | ca. **50 g** | Dichtungs-Tüllen |

→ **2 × 1 kg PETG-Spule** und **1 × 1 kg PLA-Spule** sollten ausreichen, mit Reserve. Bei großem Außengehäuse ggf. eine zweite PLA-Spule einplanen.

---

## 4. Druck-Profile / Slicer-Empfehlung (PrusaSlicer)

### Wasserkontakt-Teile (Tank, Innentopf)
- Düse: 0.4 mm
- Layer: 0.2 mm
- Perimeter: **3**
- Infill: **15 %** im Inneren, aber **Wände 100 %** (Spirale-Vase-Modus für Tank ist verlockend, aber zu dünn)
- Bottom Layers: **6**
- Druckgeschwindigkeit: max. 60 mm/s (sauberer Layer-Bond für Dichtheit)
- Optional: nach dem Druck mit lebensmittelechtem Epoxidharz innen dünn versiegeln, falls Tank leckt

### Elektronik-Gehäuse
- Standard-PLA-Profil (0.2 mm, 15 % Infill, 2 Perimeter)
- Schraubdom-Inserts: M3 Heat-Set-Inserts einschmelzen oder direkt Gewinde drucken

---

## 5. Wasserdichtheits-Test (vor Inbetriebnahme!)

Jeder gedruckte Tank wird **vor Einbau der Elektronik** getestet:

1. Tank mit Wasser füllen
2. 24 h auf Küchenpapier stehen lassen
3. Trocken? → einsatzbereit
4. Feuchte Spuren? → innen mit lebensmittelechtem Epoxidharz versiegeln und erneut testen

---

## 6. Konsequenzen für andere Dokumente

| Dokument | Update |
|---|---|
| A3 Einkaufsliste | ✅ Filament-Mengen konkretisiert (2× PETG + 1× PLA + opt. TPU) |
| A6 Doppeltopf | ✅ Architektur „Topf am Gehäuse, Tank schwebt auf Wägezelle" eingearbeitet |
| **NEU:** Außengehäuse T8 ist tragendes Bauteil — muss Topf (~3 kg feucht) + Tank-Lasten sicher aufnehmen |
| **Geändert:** T6 ist kein Wägezellen-Träger mehr, sondern ein einfacher Sensor-Halter (Klemme für zweiten Feuchte-Sensor im Tank) |
| **Geändert:** T7 hat keinen HX711-Slot mehr — nur Arduino + Relais |
