AQMS COMPLETE FLASK PROJECT — PYTHON 3.12

1. Hardware connections
   MQ-7 AO   -> Arduino Uno A0
   MQ-135 AO -> Arduino Uno A1
   Both VCC  -> 5V (check the module's rated supply)
   Both GND  -> GND
   Arduino -> USB -> PC

2. Upload arduino/aqms_dual_sensor.ino using Arduino IDE.
   Select the correct board and COM port. Set Serial Monitor to 9600 only for testing.
   CLOSE Serial Monitor before starting Flask because only one program can own COM3.

3. Open PowerShell in this project folder:
   py -3.12 -m venv venv
   .\venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   python app.py

4. Open http://127.0.0.1:5000

5. Pages:
   /             Home
   /dashboard    Live dashboard
   /pollutants   Sensor details
   /historical   SQLite history (auto-refreshes)
   /about        Project details

6. IMPORTANT MEASUREMENT LIMITATIONS
   - The website calculates voltage = raw ADC * 5.0 / 1023.
   - PPM calculations use illustrative Rs/R0 power curves. The R0 values and
     coefficients in app.py are example starting values and MUST be calibrated
     for the actual sensor, module circuit and target gas.
   - MQ-135 responds to multiple gases. Its value is displayed as an experimental
     gas-equivalent estimate, not a selective CO2 or other pollutant reading.
   - MQ-7 needs its specified heater cycle (high/low heater voltage) and calibration
     for reliable CO measurement. This simple wiring/sketch does not implement
     the heater cycle. Do not use it for safety decisions.
   - IAQI is a student-project demonstration score using custom illustrative
     bands. It is NOT official CPCB AQI and must not be used for health decisions.
   - For official AQI, use suitable pollutant-specific calibrated instruments and
     the applicable CPCB calculation method.

7. If COM3 PermissionError appears:
   - Stop Flask with Ctrl+C.
   - Close Arduino IDE Serial Monitor and any serial terminal.
   - Check Device Manager > Ports (COM & LPT) for the Arduino COM port.
   - Update SERIAL_PORT in app.py if it is not COM3.
   - Start Flask again.

8. If /static CSS gives 404:
   Confirm file exists at static/css/style.css. Templates use:
   {{ url_for('static', filename='css/style.css') }}

9. Calibration:
   MQ sensors need burn-in/preheat and calibration in known conditions/reference
   gas. Determine sensor R0 from the sensor datasheet/test setup. Do not assume
   the example R0 values are accurate.
