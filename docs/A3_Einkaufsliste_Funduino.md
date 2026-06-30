# A3 — Einkaufsliste (Funduino) · FreshPlantia

**Stand:** 2026-05-05 · **Prototyp-Umfang:** 1 Topf-Node (vereinfacht)
**Bezug:** funduino.de
**Bereits vorhanden:** Raspberry Pi, Netzteil, SD-Karte, USB-Kabel, Arduino Uno, Breadboard, Jumper-Kabel, Relais-Modul, Bodenfeuchtigkeitssensor

---

## 1. Zentrale

Raspberry Pi bereits vorhanden — kein Kauf nötig.
Verbindung zum Arduino per USB (kein WLAN).

---

## 2. Topf-Node — zu kaufen

| # | Bauteil | Menge | Zweck |
|---|---|---|---|
| 1 | **Funduino 5 V Mini-Tauchpumpe** | 1 | Wasser pumpen |
| 2 | **Funduino Silikonschlauch Ø 6 mm** (1 m) | 1 m | Wasserleitung |
| 3 | **Kapazitiver Bodenfeuchte-Sensor** (falls nicht vorhanden) | 1 | Bodenfeuchte → A0 |
| 4 | **Kapazitiver Feuchte-Sensor (zweiter)** | 1 | Tank-Wasserstand → A1 |

> Sensor 4 ist identisch mit Sensor 3 — beide sind derselbe kapazitive Typ.
> Sensor 4 wird im Tank auf ca. 20 % Füllhöhe montiert und erkennt ob Wasser vorhanden ist.

---

## 3. Zusammenfassung für Lehrer

**Zu bestellen:**
- 1× 5 V Mini-Tauchpumpe
- 1 m Silikonschlauch Ø 6 mm
- 1× Kapazitiver Feuchtigkeitssensor (für Tank) — falls nur einer vorhanden

**Nicht mehr nötig:** ESP32, WLAN, Touch-Display, HX711-Wägezelle, DHT22, BH1750.

---

## 4. Begründung der vereinfachten Auswahl

| Entscheidung | Begründung |
|---|---|
| Arduino statt ESP32 | Kein WLAN nötig → Arduino reicht, günstiger, einfacher |
| USB statt WLAN | Direkte serielle Verbindung Pi ↔ Arduino, kein Netzwerk-Setup |
| Kein Touch-Display | Raspberry Pi übernimmt Dashboard (Browser/Node-RED) |
| Kein HX711 / Wägezellen-Set | Zu komplex für Prototyp; ersetzt durch zweiten Feuchte-Sensor am Tank (A1) |
| Zweiter Feuchte-Sensor für Tank | Binäre Erkennung leer/OK reicht für Prototyp; gleicher Sensortyp wie Bodenfeuchte |
| Pumpe + Schlauch | Kernfunktion: Gießen bei Trockenheit |
