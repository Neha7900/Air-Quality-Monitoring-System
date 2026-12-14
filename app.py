import threading
import time
from datetime import datetime
from flask import Flask, render_template, jsonify
import serial
from serial.tools import list_ports
from database import init_database, save_reading, get_recent_readings, get_statistics

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-for-your-project"

# ---------------- HARDWARE / CALIBRATION SETTINGS ----------------
SERIAL_PORT = "COM3"       # Change this if Device Manager shows another COM port
BAUD_RATE = 9600
VCC = 5.0
ADC_MAX = 1023
RL_KOHM = 10.0

# IMPORTANT: These are starting/example calibration values, not universal constants.
# Calibrate R0 for YOUR sensor/module before treating the estimates as meaningful.
MQ7_R0_KOHM = 5.0
MQ135_R0_KOHM = 10.0

# MQ-7 approximate CO curve coefficients (must be validated against calibration gas).
MQ7_A = 22.073
MQ7_B = 0.66659

# MQ-135 example curve often used for CO2-equivalent demonstrations.
# MQ-135 is cross-sensitive; this is NOT a selective or certified CO2 measurement.
MQ135_A = 116.602
MQ135_B = 2.769

# In-memory latest reading used by live dashboard.
latest_lock = threading.Lock()
latest = {
    "connected": False,
    "co_raw": None, "co_voltage": None, "co_ppm": None,
    "mq135_raw": None, "mq135_voltage": None, "mq135_ppm": None,
    "iaqi": None, "category": "Waiting for sensor data",
    "alert": "Connect the Arduino to begin monitoring.",
    "timestamp": None, "location": "Kolhapur", "error": "Waiting for Arduino data"
}
serial_thread_started = False


def sensor_ppm(raw, r0, a, b):
    """Experimental Rs/R0 curve estimate. Requires correct module circuit and R0 calibration."""
    if raw is None or raw <= 0:
        return 0.0
    voltage = (raw / ADC_MAX) * VCC
    if voltage <= 0 or voltage >= VCC:
        return 0.0
    # Assumes AO behaves as the divider output across RL.
    rs = RL_KOHM * (VCC - voltage) / voltage
    ratio = max(rs / max(r0, 0.001), 0.001)
    ppm = a * (ratio ** (-b))
    return round(max(0.0, min(ppm, 100000.0)), 2)


def calculate_iaqi(co_ppm, mq135_ppm):
    """
    Project-only indicative score (0-500), NOT CPCB/official AQI.
    Uses configurable demonstration bands and the higher of two sub-indices.
    """
    def sub_index(value, bands):
        for low, high, idx_low, idx_high in bands:
            if low <= value <= high:
                if high == low:
                    return idx_high
                return round(idx_low + (value - low) * (idx_high - idx_low) / (high - low))
        return 500

    # Demonstration bands only. Replace after documented calibration/validation.
    co_bands = [
        (0, 4, 0, 50), (4.01, 9, 51, 100), (9.01, 15, 101, 150),
        (15.01, 30, 151, 200), (30.01, 50, 201, 300), (50.01, 100000, 301, 500)
    ]
    mq_bands = [
        (0, 400, 0, 50), (400.01, 800, 51, 100), (800.01, 1200, 101, 150),
        (1200.01, 2000, 151, 200), (2000.01, 5000, 201, 300),
        (5000.01, 100000, 301, 500)
    ]
    return max(sub_index(co_ppm, co_bands), sub_index(mq135_ppm, mq_bands))


def status_for_iaqi(score):
    if score <= 50:
        return "Good", "Air quality appears good based on the project's indicative sensor score."
    if score <= 100:
        return "Moderate", "Acceptable for many people; unusually sensitive people should take care."
    if score <= 150:
        return "Poor", "Sensitive people may experience discomfort. Reduce prolonged outdoor exertion."
    if score <= 200:
        return "Very Poor", "Health alert: reduce outdoor activity and improve ventilation where appropriate."
    return "Severe", "Serious health alert: avoid unnecessary outdoor exposure and seek cleaner indoor air."


def process_raw_readings(co_raw, mq135_raw):
    co_voltage = round((co_raw / ADC_MAX) * VCC, 3)
    mq135_voltage = round((mq135_raw / ADC_MAX) * VCC, 3)
    co_ppm = sensor_ppm(co_raw, MQ7_R0_KOHM, MQ7_A, MQ7_B)
    mq135_ppm = sensor_ppm(mq135_raw, MQ135_R0_KOHM, MQ135_A, MQ135_B)
    iaqi = calculate_iaqi(co_ppm, mq135_ppm)
    category, alert = status_for_iaqi(iaqi)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    reading = {
        "connected": True,
        "co_raw": co_raw, "co_voltage": co_voltage, "co_ppm": co_ppm,
        "mq135_raw": mq135_raw, "mq135_voltage": mq135_voltage,
        "mq135_ppm": mq135_ppm, "iaqi": iaqi, "category": category,
        "alert": alert, "timestamp": now, "location": "Kolhapur", "error": None
    }
    with latest_lock:
        latest.update(reading)
    save_reading(reading)
    return reading


def serial_reader():
    """Arduino must send one CSV line per sample: MQ7_raw,MQ135_raw"""
    while True:
        try:
            with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2) as ser:
                time.sleep(2)  # allow Arduino to reset after opening serial
                while True:
                    line = ser.readline().decode("utf-8", errors="ignore").strip()
                    if not line:
                        continue
                    parts = line.split(",")
                    if len(parts) != 2:
                        continue
                    try:
                        co_raw, mq135_raw = int(parts[0]), int(parts[1])
                        if 0 <= co_raw <= ADC_MAX and 0 <= mq135_raw <= ADC_MAX:
                            process_raw_readings(co_raw, mq135_raw)
                    except ValueError:
                        continue
        except Exception as exc:
            with latest_lock:
                latest["connected"] = False
                latest["error"] = str(exc)
            time.sleep(4)


@app.route("/")
def home():
    with latest_lock:
        current = dict(latest)
    return render_template("home.html", current=current)


@app.route("/dashboard")
def dashboard():
    with latest_lock:
        current = dict(latest)
    return render_template("dashboard.html", current=current)


@app.route("/pollutants")
def pollutants():
    with latest_lock:
        current = dict(latest)
    return render_template("pollutants.html", current=current)


@app.route("/historical")
def historical():
    rows = get_recent_readings(100)
    return render_template("historical.html", rows=rows)


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/api/latest")
def api_latest():
    with latest_lock:
        return jsonify(dict(latest))


@app.route("/api/history")
def api_history():
    return jsonify(get_recent_readings(100))


@app.route("/api/statistics")
def api_statistics():
    return jsonify(get_statistics())


def start_serial_reader():
    global serial_thread_started
    if not serial_thread_started:
        thread = threading.Thread(target=serial_reader, daemon=True)
        thread.start()
        serial_thread_started = True


if __name__ == "__main__":
    init_database()
    start_serial_reader()
    app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False)
