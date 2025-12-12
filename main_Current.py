
# archivo: api_invernadero.py
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# Permitir conexiones desde cualquier IP
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Estados del sistema
led_state = False
pump_state = False
soil_humidity = 0  # 0-100%
water_level = 0  # 0-100%


class DeviceCommand(BaseModel):
    state: bool


class SensorData(BaseModel):
    soilHumidity: int
    waterLevel: int


# API: obtener todos los datos de sensores y estados
@app.get("/sensors")
def get_sensors():
    return {
        "soilHumidity": soil_humidity,
        "waterLevel": water_level,
        "pumpState": pump_state,
        "ledState": led_state
    }


# API: actualizar datos de sensores (el ESP enviará estos datos)
@app.post("/sensors")
def update_sensors(data: SensorData):
    global soil_humidity, water_level
    soil_humidity = data.soilHumidity
    water_level = data.waterLevel
    return {
        "soilHumidity": soil_humidity,
        "waterLevel": water_level
    }


# API: control de LED
@app.get("/led")
def get_led():
    return {"led": led_state}


@app.post("/led")
def set_led(cmd: DeviceCommand):
    global led_state
    led_state = cmd.state
    return {"led": led_state}


# API: control de bomba
@app.get("/pump")
def get_pump():
    return {"pump": pump_state}


@app.post("/pump")
def set_pump(cmd: DeviceCommand):
    global pump_state
    pump_state = cmd.state
    return {"pump": pump_state}


# Página HTML
@app.get("/", response_class=HTMLResponse)
def home():
    html_content = """
    <!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Invernadero Automático</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            min-height: 100vh;
            background: linear-gradient(135deg, #2ecc71 0%, #27ae60 100%);
            padding: 20px;
        }

        .container {
            max-width: 900px;
            margin: 0 auto;
        }

        header {
            background: white;
            padding: 30px;
            border-radius: 20px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
            text-align: center;
            margin-bottom: 20px;
        }

        h1 {
            color: #27ae60;
            font-size: 2.5em;
            margin-bottom: 10px;
        }

        .subtitle {
            color: #666;
            font-size: 1.1em;
        }

        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }

        .card {
            background: white;
            padding: 25px;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
        }

        .card-title {
            font-size: 1.3em;
            color: #333;
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .icon {
            font-size: 1.5em;
        }

        .sensor-value {
            font-size: 3em;
            font-weight: bold;
            color: #27ae60;
            text-align: center;
            margin: 20px 0;
        }

        .sensor-label {
            text-align: center;
            color: #666;
            font-size: 0.9em;
        }

        .progress-bar {
            width: 100%;
            height: 30px;
            background: #e0e0e0;
            border-radius: 15px;
            overflow: hidden;
            margin: 15px 0;
            position: relative;
        }

        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #3498db 0%, #2980b9 100%);
            transition: width 0.5s ease;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: bold;
        }

        .humidity-bar .progress-fill {
            background: linear-gradient(90deg, #e67e22 0%, #d35400 100%);
        }

        .control-group {
            display: flex;
            gap: 10px;
            margin-top: 15px;
        }

        button {
            flex: 1;
            padding: 15px;
            font-size: 1em;
            font-weight: 600;
            border: none;
            border-radius: 10px;
            cursor: pointer;
            transition: all 0.3s ease;
            text-transform: uppercase;
        }

        .btn-on {
            background: linear-gradient(135deg, #2ecc71 0%, #27ae60 100%);
            color: white;
        }

        .btn-on:hover:not(:disabled) {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(46, 204, 113, 0.4);
        }

        .btn-off {
            background: linear-gradient(135deg, #e74c3c 0%, #c0392b 100%);
            color: white;
        }

        .btn-off:hover:not(:disabled) {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(231, 76, 60, 0.4);
        }

        button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }

        .status-indicator {
            display: inline-block;
            width: 15px;
            height: 15px;
            border-radius: 50%;
            margin-left: 10px;
        }

        .status-on {
            background: #2ecc71;
            box-shadow: 0 0 10px #2ecc71;
        }

        .status-off {
            background: #95a5a6;
        }

        .alert {
            background: #fff3cd;
            border-left: 4px solid #ffc107;
            padding: 15px;
            border-radius: 8px;
            margin-top: 15px;
            color: #856404;
        }

        .alert-danger {
            background: #f8d7da;
            border-left-color: #dc3545;
            color: #721c24;
        }

        .last-update {
            text-align: center;
            color: white;
            margin-top: 20px;
            font-size: 0.9em;
        }

        @media (max-width: 768px) {
            h1 {
                font-size: 1.8em;
            }

            .sensor-value {
                font-size: 2em;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🌱 Invernadero Automático</h1>
            <p class="subtitle">Sistema de Monitoreo y Control</p>
        </header>

        <div class="grid">
            <!-- Humedad del Suelo -->
            <div class="card">
                <div class="card-title">
                    <span class="icon">💧</span>
                    Humedad del Suelo
                </div>
                <div class="sensor-value" id="humidity">--</div>
                <div class="sensor-label">Porcentaje de humedad</div>
                <div class="progress-bar humidity-bar">
                    <div class="progress-fill" id="humidityBar" style="width: 0%">0%</div>
                </div>
                <div id="humidityAlert"></div>
            </div>

            <!-- Nivel de Agua -->
            <div class="card">
                <div class="card-title">
                    <span class="icon">🚰</span>
                    Nivel de Agua
                </div>
                <div class="sensor-value" id="waterLevel">--</div>
                <div class="sensor-label">Porcentaje de capacidad</div>
                <div class="progress-bar">
                    <div class="progress-fill" id="waterBar" style="width: 0%">0%</div>
                </div>
                <div id="waterAlert"></div>
            </div>

            <!-- Control de Bomba -->
            <div class="card">
                <div class="card-title">
                    <span class="icon">⚙️</span>
                    Bomba de Agua
                    <span class="status-indicator status-off" id="pumpStatus"></span>
                </div>
                <div class="sensor-label" style="margin: 20px 0;">
                    Estado: <strong id="pumpText">APAGADA</strong>
                </div>
                <div class="control-group">
                    <button class="btn-on" onclick="togglePump(true)" id="btnPumpOn">
                        Encender
                    </button>
                    <button class="btn-off" onclick="togglePump(false)" id="btnPumpOff">
                        Apagar
                    </button>
                </div>
            </div>

            <!-- Control de LED -->
            <div class="card">
                <div class="card-title">
                    <span class="icon">💡</span>
                    Iluminación LED
                    <span class="status-indicator status-off" id="ledStatus"></span>
                </div>
                <div class="sensor-label" style="margin: 20px 0;">
                    Estado: <strong id="ledText">APAGADO</strong>
                </div>
                <div class="control-group">
                    <button class="btn-on" onclick="toggleLed(true)" id="btnLedOn">
                        Encender
                    </button>
                    <button class="btn-off" onclick="toggleLed(false)" id="btnLedOff">
                        Apagar
                    </button>
                </div>
            </div>
        </div>

        <div class="last-update">
            Última actualización: <span id="lastUpdate">--:--:--</span>
        </div>
    </div>

    <script>
        // Actualizar datos de sensores
        async function updateSensors() {
            try {
                const res = await fetch('/sensors');
                const data = await res.json();

                // Humedad del suelo
                const humidity = data.soilHumidity || 0;
                document.getElementById('humidity').textContent = humidity + '%';
                document.getElementById('humidityBar').style.width = humidity + '%';
                document.getElementById('humidityBar').textContent = humidity + '%';

                const humidityAlert = document.getElementById('humidityAlert');
                if (humidity < 30) {
                    humidityAlert.innerHTML = '<div class="alert alert-danger">⚠️ Humedad baja - Se requiere riego</div>';
                } else if (humidity > 80) {
                    humidityAlert.innerHTML = '<div class="alert">ℹ️ Humedad alta - Riego no necesario</div>';
                } else {
                    humidityAlert.innerHTML = '';
                }

                // Nivel de agua
                const waterLevel = data.waterLevel || 0;
                document.getElementById('waterLevel').textContent = waterLevel + '%';
                document.getElementById('waterBar').style.width = waterLevel + '%';
                document.getElementById('waterBar').textContent = waterLevel + '%';

                const waterAlert = document.getElementById('waterAlert');
                if (waterLevel < 20) {
                    waterAlert.innerHTML = '<div class="alert alert-danger">⚠️ Nivel bajo - Rellenar depósito</div>';
                } else if (waterLevel < 50) {
                    waterAlert.innerHTML = '<div class="alert">ℹ️ Nivel medio</div>';
                } else {
                    waterAlert.innerHTML = '';
                }

                // Estado de la bomba
                updateDeviceStatus('pump', data.pumpState);

                // Estado del LED
                updateDeviceStatus('led', data.ledState);

                // Actualizar timestamp
                const now = new Date();
                document.getElementById('lastUpdate').textContent = now.toLocaleTimeString();

            } catch (error) {
                console.error('Error al obtener datos:', error);
            }
        }

        // Actualizar estado de dispositivos
        function updateDeviceStatus(device, state) {
            const statusEl = document.getElementById(`${device}Status`);
            const textEl = document.getElementById(`${device}Text`);

            if (state) {
                statusEl.className = 'status-indicator status-on';
                textEl.textContent = device === 'pump' ? 'ENCENDIDA' : 'ENCENDIDO';
                textEl.style.color = '#2ecc71';
            } else {
                statusEl.className = 'status-indicator status-off';
                textEl.textContent = device === 'pump' ? 'APAGADA' : 'APAGADO';
                textEl.style.color = '#95a5a6';
            }
        }

        // Controlar bomba
        async function togglePump(state) {
            const btnOn = document.getElementById('btnPumpOn');
            const btnOff = document.getElementById('btnPumpOff');
            btnOn.disabled = true;
            btnOff.disabled = true;

            try {
                await fetch('/pump', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ state: state })
                });
                await updateSensors();
            } catch (error) {
                console.error('Error al controlar bomba:', error);
            } finally {
                btnOn.disabled = false;
                btnOff.disabled = false;
            }
        }

        // Controlar LED
        async function toggleLed(state) {
            const btnOn = document.getElementById('btnLedOn');
            const btnOff = document.getElementById('btnLedOff');
            btnOn.disabled = true;
            btnOff.disabled = true;

            try {
                await fetch('/led', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ state: state })
                });
                await updateSensors();
            } catch (error) {
                console.error('Error al controlar LED:', error);
            } finally {
                btnOn.disabled = false;
                btnOff.disabled = false;
            }
        }

        // Actualizar cada 2 segundos
        setInterval(updateSensors, 2000);
        updateSensors();
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html_content)
