import serial
import json
import threading
import time
import logging
from datetime import datetime
from db import init_db, save_reading, save_alert, get_unseen_alerts, get_active_plant, update_last_watered, increment_tank_cycles, reset_tank_cycles, save_wet_phase, get_wet_phases
import paho.mqtt.client as mqtt_lib

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

CONFIG_PATH = "config.json"
WET_PHASE_COOLDOWN_HOURS = 2  # Mindestabstand zwischen zwei Nassphasen

def _can_register_wet_phase(plant_id: int) -> bool:
    phases = get_wet_phases(plant_id, limit=1)
    if not phases:
        return True
    last_ts = datetime.fromisoformat(phases[0]["timestamp"])
    return (datetime.now() - last_ts).total_seconds() / 3600 >= WET_PHASE_COOLDOWN_HOURS

_serial: serial.Serial = None
_mqtt_client = None
_lock = threading.Lock()

MQTT_TOPIC_SENSORS = "freshplantia/sensors"
MQTT_TOPIC_CMD     = "freshplantia/cmd"

_latest = {
    "moisture": 0,
    "tank_raw": 0,
    "tank_has_water": True,
    "tank_remaining_ml": 0,
    "pump": False,
    "last_watered_at": None,
    "tank_low": False,
    "pending_irrigation": False,
    "demo_mode": False,
    "alerts": [],
    "_was_soil_dry": False,
    "_last_pump_at": None,
    "_pump_validation_pending": False,
    "external_moisture_detected": False,
    "last_wet_phase": None,
}

PUMP_VALIDATION_TIMEOUT_SECONDS = 30  # Warnung wenn nach 30s immer noch kein Feuchteanstieg

# --- Config ---

def load_config() -> dict:
    with open(CONFIG_PATH) as f:
        return json.load(f)

def save_config(cfg: dict):
    with open(CONFIG_PATH, "w") as f:
        json.dump(cfg, f, indent=2)

def get_tank_remaining_ml(plant: dict) -> int:
    used = plant.get("tank_cycles_used", 0) * plant.get("pump_ml_per_cycle", 50)
    return max(0, plant.get("tank_volume_ml", 1000) - used)

# --- Pumpe ---

def send_command(cmd: str):
    cfg = load_config()
    if cfg.get("connection", "serial") == "mqtt":
        if _mqtt_client and _mqtt_client.is_connected():
            _mqtt_client.publish(MQTT_TOPIC_CMD, cmd)
            logging.info(f"CMD → Arduino (MQTT): {cmd}")
    else:
        if _serial and _serial.is_open:
            _serial.write((cmd + "\n").encode())
            logging.info(f"CMD → Arduino (Serial): {cmd}")

def _pump_cycle(duration: int):
    with _lock:
        _latest["pump"] = True
    send_command("PUMP_ON")
    time.sleep(duration)
    send_command("PUMP_OFF")

    now_iso = datetime.now().isoformat()
    plant = get_active_plant()
    if plant:
        update_last_watered(plant["id"], now_iso)
        increment_tank_cycles(plant["id"])
        plant = get_active_plant()  # reload with updated cycles

    tank_remaining = get_tank_remaining_ml(plant) if plant else 0
    with _lock:
        _latest["pump"] = False
        _latest["pending_irrigation"] = False
        _latest["last_watered_at"] = now_iso
        _latest["tank_remaining_ml"] = tank_remaining
        _latest["_last_pump_at"] = now_iso
        _latest["_pump_validation_pending"] = True

def _get_pump_duration(plant: dict, cfg: dict) -> float:
    ml_per_cycle   = plant["pump_ml_per_cycle"] if plant else 50
    ml_per_second  = cfg.get("pump_ml_per_second", 10)
    return ml_per_cycle / ml_per_second

def manual_pump():
    plant = get_active_plant()
    cfg   = load_config()
    threading.Thread(target=_pump_cycle, args=(_get_pump_duration(plant, cfg),), daemon=True).start()

def confirm_irrigation():
    """Trigger pump when user confirms in demo mode."""
    plant = get_active_plant()
    cfg   = load_config()
    with _lock:
        if not _latest["pending_irrigation"]:
            return False
    threading.Thread(target=_pump_cycle, args=(_get_pump_duration(plant, cfg),), daemon=True).start()
    return True

# --- Steuerlogik ---

def _check_and_act(moisture: int, tank_raw: int, cfg: dict):
    now = datetime.now()
    plant = get_active_plant()
    if not plant:
        return

    moisture_thr      = plant["moisture_threshold"]
    interval_hours    = plant.get("watering_interval_hours", 24)
    pump_duration     = _get_pump_duration(plant, cfg)
    last_watered_at   = plant.get("last_watered_at")
    # Standard für kapazitive Sensoren: niedriger Rohwert = nass / Wasser.
    # Der Wert wird beim Aufbau mit den tatsächlichen Sensoren kalibriert.
    tank_thr          = cfg.get("tank_low_threshold", 500)

    tank_has_water = tank_raw < tank_thr
    demo_mode      = cfg.get("demo_mode", False)

    with _lock:
        was_empty = not _latest["tank_has_water"]

    # Tank wurde nachgefüllt: Sensor meldet wieder Wasser nach einer Leerphase
    if tank_has_water and was_empty:
        reset_tank_cycles(plant["id"])
        plant = get_active_plant()  # reload with reset cycles
        logging.info("Tank nachgefüllt erkannt – Zähler zurückgesetzt")

    tank_remaining = get_tank_remaining_ml(plant)
    tank_low       = not tank_has_water or tank_remaining <= 0

    soil_dry = moisture > moisture_thr

    with _lock:
        was_dry                      = _latest["_was_soil_dry"]
        _latest["tank_has_water"]    = tank_has_water
        _latest["tank_remaining_ml"] = tank_remaining
        _latest["demo_mode"]         = demo_mode
        _latest["last_watered_at"]   = last_watered_at
        _latest["_was_soil_dry"]     = soil_dry
        phases = get_wet_phases(plant["id"], limit=1)
        _latest["last_wet_phase"] = phases[0] if phases else None

        if tank_low and not _latest["tank_low"]:
            msg = f"[{plant['name']}] Tank ist fast leer – bitte Wasser nachfüllen!"
            save_alert("tank_low", msg, plant_id=plant["id"])
            logging.warning(msg)
        _latest["tank_low"] = tank_low

        pump_running = _latest["pump"]
        pending      = _latest["pending_irrigation"]

    # Sensor registriert Nassphase (trocken → feucht)
    if was_dry and not soil_dry:
        with _lock:
            last_pump_at      = _latest["_last_pump_at"]
            pump_val_pending  = _latest["_pump_validation_pending"]

        just_pumped = False
        if last_pump_at:
            just_pumped = (now - datetime.fromisoformat(last_pump_at)).total_seconds() < 60

        cause = "system" if just_pumped else "extern"

        if _can_register_wet_phase(plant["id"]):
            save_wet_phase(plant["id"], cause)
            # Externes Wasser (z. B. manuelles Gießen oder Regen) zählt für
            # die Bewässerungsplanung wie ein Gießereignis: Das Intervall
            # beginnt neu, ohne einen Pumpzyklus oder Tankverbrauch zu buchen.
            if cause == "extern":
                now_iso = now.isoformat()
                update_last_watered(plant["id"], now_iso)
                last_watered_at = now_iso
            phases = get_wet_phases(plant["id"], limit=1)
            with _lock:
                _latest["last_wet_phase"]           = phases[0] if phases else None
                _latest["_pump_validation_pending"]  = False
                _latest["external_moisture_detected"] = (cause == "extern")
                if cause == "extern":
                    _latest["last_watered_at"] = last_watered_at
            logging.info(f"Nassphase registriert: {cause}")

    # Pumpe lief, aber Boden bleibt trocken → Tank leer
    with _lock:
        pump_val_pending = _latest["_pump_validation_pending"]
        last_pump_at     = _latest["_last_pump_at"]

    if pump_val_pending and last_pump_at and soil_dry:
        if (now - datetime.fromisoformat(last_pump_at)).total_seconds() > PUMP_VALIDATION_TIMEOUT_SECONDS:
            with _lock:
                _latest["_pump_validation_pending"] = False
            plant = get_active_plant()
            save_alert("pump_no_effect", f"[{plant['name'] if plant else '?'}] Gießversuch ohne Wirkung – Tank möglicherweise leer!", plant_id=plant["id"] if plant else None)
            logging.warning("Pumpe lief, aber kein Feuchteanstieg erkannt → Tank leer?")

    # Zurücksetzen sobald Boden wieder trocken wird
    if soil_dry:
        with _lock:
            _latest["external_moisture_detected"] = False

    if pump_running or pending:
        return

    # Schritt 1: Nutzerregel – Intervall abgelaufen?
    if last_watered_at:
        elapsed_hours = (now - datetime.fromisoformat(last_watered_at)).total_seconds() / 3600
        if elapsed_hours < interval_hours:
            return  # Intervall noch nicht abgelaufen

    # Schritt 2: Sensor – Boden trocken?
    if not soil_dry:
        return  # Boden noch feucht

    # Schritt 3: Tank vorhanden?
    if tank_low:
        return

    # Bewässerung auslösen
    if demo_mode:
        logging.info("Demo-Modus: Bewässerung ausstehend – warte auf Nutzerbestätigung")
        with _lock:
            _latest["pending_irrigation"] = True
    else:
        logging.info("Boden trocken + Intervall abgelaufen → Pumpe starten")
        threading.Thread(target=_pump_cycle, args=(pump_duration,), daemon=True).start()

# --- MQTT-Loop ---

def mqtt_loop():
    global _mqtt_client
    init_db()

    cfg = load_config()
    if cfg.get("simulation", False):
        _sim_loop()
        return

    def on_connect(client, userdata, flags, rc):
        if rc == 0:
            logging.info("MQTT verbunden")
            client.subscribe(MQTT_TOPIC_SENSORS)
        else:
            logging.error(f"MQTT Verbindungsfehler: rc={rc}")

    def on_message(client, userdata, msg):
        try:
            data = json.loads(msg.payload.decode())
        except (json.JSONDecodeError, UnicodeDecodeError):
            logging.warning(f"Ungültiges MQTT Payload: {msg.payload}")
            return

        moisture = data.get("erde", 0)
        tank_raw = data.get("tank", 0)
        pump     = data.get("pump", False)

        with _lock:
            _latest["moisture"] = moisture
            _latest["tank_raw"] = tank_raw
            _latest["pump"]     = pump
            _latest["alerts"]   = get_unseen_alerts()

        save_reading(moisture, tank_raw, pump)
        logging.info(f"Feuchte={moisture} Tank={tank_raw} Pumpe={'AN' if pump else 'AUS'}")

        cfg = load_config()
        _check_and_act(moisture, tank_raw, cfg)

    broker = cfg.get("mqtt_broker", "localhost")
    port   = cfg.get("mqtt_port", 1883)

    while True:
        try:
            _mqtt_client = mqtt_lib.Client()
            _mqtt_client.on_connect = on_connect
            _mqtt_client.on_message = on_message
            _mqtt_client.connect(broker, port, keepalive=60)
            logging.info(f"Verbinde mit MQTT Broker {broker}:{port}")
            _mqtt_client.loop_forever()
        except Exception as e:
            logging.error(f"MQTT-Fehler: {e} – Neuversuch in 5s")
            time.sleep(5)

# --- Serial-Loop ---

def _sim_loop():
    import random
    init_db()
    logging.info("Simulationsmodus aktiv")
    moisture = 600
    while True:
        moisture = max(0, min(1023, moisture + random.randint(-30, 10)))
        tank_raw = 600
        with _lock:
            _latest["moisture"] = moisture
            _latest["tank_raw"] = tank_raw
            _latest["alerts"]   = get_unseen_alerts()
        save_reading(moisture, tank_raw, _latest["pump"])
        cfg = load_config()
        _check_and_act(moisture, tank_raw, cfg)
        time.sleep(0.5)

def serial_loop():
    global _serial
    init_db()

    cfg = load_config()
    if cfg.get("connection", "serial") == "mqtt":
        mqtt_loop()
        return

    if cfg.get("simulation", False):
        _sim_loop()
        return

    while True:
        try:
            cfg  = load_config()
            port = cfg.get("serial_port", "/dev/ttyUSB0")
            _serial = serial.Serial(port, 9600, timeout=2)
            logging.info(f"Verbunden mit Arduino auf {port}")

            while True:
                line = _serial.readline().decode("utf-8", errors="ignore").strip()
                if not line:
                    continue

                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    logging.warning(f"Ungültiges JSON: {line}")
                    continue

                moisture = data.get("erde", 0)
                tank_raw = data.get("tank", 0)
                pump     = data.get("pump", False)

                with _lock:
                    _latest["moisture"] = moisture
                    _latest["tank_raw"] = tank_raw
                    _latest["pump"]     = pump
                    _latest["alerts"]   = get_unseen_alerts()

                save_reading(moisture, tank_raw, pump)
                logging.info(f"Feuchte={moisture} Tank={tank_raw} Pumpe={'AN' if pump else 'AUS'}")

                cfg = load_config()
                _check_and_act(moisture, tank_raw, cfg)

        except serial.SerialException as e:
            logging.error(f"Serial-Fehler: {e} – Neuversuch in 5s")
            time.sleep(5)

def get_latest() -> dict:
    with _lock:
        return dict(_latest)
