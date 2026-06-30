# A9 — Blockschaltplan: FreshPlantia

**Systemarchitektur im Überblick** · Stand: 2026-06-02 (Prototyp-Entscheidungen eingearbeitet)

---

```mermaid
graph TB
    subgraph Physical["🏠 Physische Welt"]
        P[🌱 Pflanze + Erde]
        S1["Kapazitiver Bodenfeuchtesensor (A0)"]
        S2["Kapazitiver Feuchte-Sensor Tank (A1)"]
        PU["5 V Mini-Tauchpumpe"]
        TANK["Wassertank (Reservoir + Auffang)"]
        REL["1-Kanal Relais 5 V, opto-isoliert"]
    end

    subgraph Node["🔌 Arduino / Funduino Uno"]
        MCU["Arduino Mikrocontroller"]
        FW["Arduino Firmware (ArduinoJson)"]
    end

    subgraph Central["🖥️ Zentrale — Raspberry Pi"]
        SR["Python Serial-Reader (PySerial)"]
        CTRL["Steuerlogik (controller.py)"]
        FL["Flask Web-Server (app.py)"]
        DB[("SQLite (Historie)")]
        CFG["config.json (Schwellwerte)"]
    end

    subgraph UI["📱 Benutzeroberfläche"]
        BROWSER["Browser (Handy / PC / Laptop)"]
    end

    subgraph User["👤 Benutzer"]
        TEACHER["Nutzer"]
    end

    %% Sensorik --> Arduino
    S1 -->|"analog 0–1023 (Pin A0)"| MCU
    S2 -->|"analog 0–1023 (Pin A1)"| MCU

    %% Arduino --> Aktoren
    MCU -->|"GPIO Pin 5"| REL
    REL -->|"schaltet"| PU
    PU -->|"fördert Wasser"| TANK
    TANK -->|"Schlauch Ø 6 mm"| P
    FW --- MCU

    %% Arduino ↔ Pi (USB Serial)
    MCU -->|"JSON via USB Serial"| SR
    SR -->|"PUMP_ON / PUMP_OFF"| MCU

    %% Pi intern
    SR --> CTRL
    CTRL --> DB
    CTRL --> CFG
    CFG --> CTRL
    CTRL --> FL
    FL --> DB

    %% UI
    FL -->|"http://pi-ip:5000"| BROWSER

    %% Benutzer
    TEACHER -->|"schaut auf"| BROWSER
    TEACHER -->|"Wasser nachfüllen"| TANK

    %% Styling
    classDef pi fill:#c8e6c9,stroke:#2e7d32,color:#1b5e20
    classDef arduino fill:#fff9c4,stroke:#f9a825,color:#795548
    classDef sensor fill:#b3e5fc,stroke:#0277bd,color:#014477
    classDef actor fill:#f3e5f5,stroke:#7b1fa2,color:#4a148c
    classDef ui fill:#ffe0b2,stroke:#ef6c00,color:#e65100
    classDef user fill:#e0e0e0,stroke:#424242,color:#212121

    class SR,CTRL,FL,DB,CFG pi
    class MCU,FW arduino
    class S1,S2,PU,REL sensor
    class TANK,P actor
    class BROWSER ui
    class TEACHER user
```

---

## Datenfluss im Detail

```mermaid
sequenceDiagram
    participant S as 🌱 Sensorik
    participant ARD as Arduino
    participant PY as Python (Pi)
    participant DB as SQLite
    participant UI as Dashboard
    participant P as Pumpe

    loop Alle 500 ms
        S->>ARD: Bodenfeuchte (A0) + Tank-Sensor (A1)
        ARD->>PY: JSON via USB Serial {"moisture", "tank", "pump"}
        PY->>DB: Werte speichern
        PY->>UI: Dashboard aktualisieren (alle 2s per JS)
    end

    alt Bodenfeuchte > moisture_threshold für >= dry_duration_seconds
        alt Tank-Sensor < tank_low_threshold (Tank OK)
            PY->>ARD: "PUMP_ON\n"
            ARD->>P: Relais schalten (Pin 5)
            P->>P: Wasser fördern (pump_duration_seconds)
            PY->>ARD: "PUMP_OFF\n"
        else Tank fast leer
            PY->>UI: 🔴 Alert: Tank nachfüllen — Pumpe gesperrt
        end
    end

    alt Nutzer klickt "Pumpe manuell"
        UI->>PY: POST /api/pump
        PY->>ARD: "PUMP_ON\n" → pump_duration_seconds → "PUMP_OFF\n"
    end

    alt Nutzer ändert Einstellungen
        UI->>PY: POST /api/config (JSON)
        PY->>PY: config.json schreiben
        Note over PY: Wirkt sofort, kein Neustart nötig
    end
```

---

## Netzwerk-Topologie (Prototyp)

```mermaid
graph LR
    subgraph LOCAL["🏠 Lokales Netz / USB"]
        PI["Raspberry Pi\n(Flask-Server :5000)"]
        ARD["Arduino / Funduino\n(USB Serial)"]
        M1[📱 Handy]
        M2[💻 PC / Laptop]
    end

    ARD -->|USB-Kabel| PI
    PI -->|WLAN / LAN| M1
    PI -->|WLAN / LAN| M2

    style PI fill:#c8e6c9,stroke:#2e7d32
    style ARD fill:#fff9c4,stroke:#f9a825
    style M1 fill:#ffe0b2,stroke:#ef6c00
    style M2 fill:#ffe0b2,stroke:#ef6c00
```

---

## Pinbelegung Arduino

| Pin | Komponente | Richtung |
|-----|-----------|----------|
| A0 | Bodenfeuchte-Sensor (Erde) | Eingang |
| A1 | Feuchte-Sensor (Tank) | Eingang |
| Pin 5 | Relais → Pumpe | Ausgang |
| USB | Raspberry Pi (Serial) | bidirektional |

---

## Vergleich: Ursprüngliche Vision vs. Prototyp

| Aspekt | Vision (Produkt) | Prototyp (Schule) |
|---|---|---|
| Mikrocontroller | ESP32 (WLAN) | Arduino / Funduino |
| Kommunikation | MQTT über WLAN | JSON über USB Serial |
| Wasserstandsmessung | HX711 + Wägezelle | Zweiter Feuchte-Sensor (A1) |
| Dashboard | Node-RED | Flask (Python) |
| Anzahl Töpfe | beliebig skalierbar | 1 (Prototyp) |
| Display | 7" Touch-Display | Browser (Handy / PC) |

---

*Dokument: A9 — Blockschaltplan · FreshPlantia · Aktualisiert 2026-06-02*
