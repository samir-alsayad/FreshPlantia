from flask import Flask, render_template, jsonify, request
import threading
import controller
from db import (
    get_latest, get_last_reading, get_unseen_alerts, mark_alerts_seen,
    get_all_plants, get_active_plant, create_plant, update_plant, delete_plant, set_active_plant,
    reset_tank_cycles, get_wet_phases
)

app = Flask(__name__)


@app.route("/")
def index():
    reading = get_last_reading()
    config  = controller.load_config()
    plants  = get_all_plants()
    active  = get_active_plant()
    return render_template("index.html", reading=reading, config=config, plants=plants, active_plant=active)


@app.route("/api/status")
def api_status():
    return jsonify(controller.get_latest())


@app.route("/api/history")
def api_history():
    return jsonify(get_latest(limit=50))


@app.route("/api/alerts")
def api_alerts():
    return jsonify(get_unseen_alerts())


@app.route("/api/alerts/seen", methods=["POST"])
def api_alerts_seen():
    mark_alerts_seen()
    return jsonify({"status": "ok"})


@app.route("/api/pump", methods=["POST"])
def api_pump():
    controller.manual_pump()
    return jsonify({"status": "pump_triggered"})


@app.route("/api/confirm", methods=["POST"])
def api_confirm():
    ok = controller.confirm_irrigation()
    if ok:
        return jsonify({"status": "confirmed"})
    return jsonify({"error": "Keine ausstehende Bewässerung"}), 400


@app.route("/api/config", methods=["GET"])
def api_config_get():
    return jsonify(controller.load_config())


@app.route("/api/config", methods=["POST"])
def api_config_set():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Kein JSON"}), 400

    cfg     = controller.load_config()
    allowed = {"demo_mode", "pump_ml_per_second", "measure_interval_ms", "serial_port"}
    for key in allowed:
        if key in data:
            cfg[key] = data[key]

    controller.save_config(cfg)
    return jsonify({"status": "ok", "config": cfg})


@app.route("/api/tank/reset", methods=["POST"])
def api_tank_reset():
    plant = get_active_plant()
    if not plant:
        return jsonify({"error": "Keine aktive Pflanze"}), 400
    reset_tank_cycles(plant["id"])
    return jsonify({"status": "ok", "tank_remaining_ml": plant["tank_volume_ml"]})


# --- Pflanzenprofile ---

@app.route("/api/plants", methods=["GET"])
def api_plants_list():
    return jsonify(get_all_plants())


@app.route("/api/plants", methods=["POST"])
def api_plants_create():
    data = request.get_json()
    if not data or not data.get("name"):
        return jsonify({"error": "Name erforderlich"}), 400
    if "tank_volume_ml" not in data:
        return jsonify({"error": "tank_volume_ml erforderlich"}), 400
    plant_id = create_plant(
        name=data["name"],
        moisture_threshold=data.get("moisture_threshold", 500),
        watering_interval_hours=data.get("watering_interval_hours", 24),
        pump_ml_per_cycle=data.get("pump_ml_per_cycle", 50),
        tank_volume_ml=data["tank_volume_ml"]
    )
    return jsonify({"status": "ok", "id": plant_id}), 201


@app.route("/api/plants/<int:plant_id>", methods=["PUT"])
def api_plants_update(plant_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Kein JSON"}), 400
    if "tank_volume_ml" not in data:
        return jsonify({"error": "tank_volume_ml erforderlich"}), 400
    update_plant(
        plant_id=plant_id,
        name=data.get("name", ""),
        moisture_threshold=data.get("moisture_threshold", 500),
        watering_interval_hours=data.get("watering_interval_hours", 24),
        pump_ml_per_cycle=data.get("pump_ml_per_cycle", 50),
        tank_volume_ml=data["tank_volume_ml"]
    )
    return jsonify({"status": "ok"})


@app.route("/api/plants/<int:plant_id>", methods=["DELETE"])
def api_plants_delete(plant_id):
    delete_plant(plant_id)
    return jsonify({"status": "ok"})


@app.route("/api/plants/<int:plant_id>/wet-phases", methods=["GET"])
def api_wet_phases(plant_id):
    return jsonify(get_wet_phases(plant_id, limit=20))


@app.route("/api/plants/<int:plant_id>/activate", methods=["POST"])
def api_plants_activate(plant_id):
    set_active_plant(plant_id)
    return jsonify({"status": "ok"})


# --- Urlaubsrechner ---

@app.route("/api/vacation", methods=["POST"])
def api_vacation():
    data = request.get_json()
    if not data or "days" not in data:
        return jsonify({"error": "Tage fehlen"}), 400

    days  = int(data["days"])
    plant = get_active_plant()
    cfg   = controller.load_config()

    if not plant:
        return jsonify({"error": "Keine aktive Pflanze"}), 400

    interval_hours = plant.get("watering_interval_hours", 24)
    ml_per_cycle   = plant.get("pump_ml_per_cycle", 50)

    cycles_per_day = 24 / interval_hours
    total_cycles   = cycles_per_day * days
    total_ml       = total_cycles * ml_per_cycle

    return jsonify({
        "days":            days,
        "cycles_per_day":  round(cycles_per_day, 1),
        "total_cycles":    round(total_cycles),
        "total_ml":        round(total_ml),
        "total_liters":    round(total_ml / 1000, 2)
    })


if __name__ == "__main__":
    import sys
    if "--sim" in sys.argv:
        cfg = controller.load_config()
        cfg["simulation"] = True
        controller.save_config(cfg)
    elif "--no-sim" in sys.argv:
        cfg = controller.load_config()
        cfg["simulation"] = False
        controller.save_config(cfg)
    t = threading.Thread(target=controller.serial_loop, daemon=True)
    t.start()
    app.run(host="0.0.0.0", port=5001, debug=False)
