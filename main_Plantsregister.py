# archivo: main.py
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional, Dict, List
import json
import os
from datetime import datetime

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

# Archivos para guardar datos
CONFIG_FILE = "greenhouse_config.json"
CUSTOM_PLANTS_FILE = "custom_plants.json"

# Plantas predeterminadas con sus configuraciones
PREDEFINED_PLANTS = {
    "tomate_cherry": {
        "name": "Tomatitos Cherry",
        "humidity_min": 60,
        "humidity_max": 80,
        "watering_interval": 8,  # horas
        "water_amount": 200,  # ml
        "description": "Ideal para espacios pequeños, requiere riego moderado"
    },
    "pimiento_mini": {
        "name": "Pimiento Mini",
        "humidity_min": 65,
        "humidity_max": 75,
        "watering_interval": 12,
        "water_amount": 150,
        "description": "Necesita humedad constante pero no encharcamiento"
    },
    "chile_serrano": {
        "name": "Chile Serrano",
        "humidity_min": 55,
        "humidity_max": 70,
        "watering_interval": 10,
        "water_amount": 180,
        "description": "Resistente, prefiere riego espaciado"
    }
}

# Configuración activa actual
current_config = {
    "plant_id": "tomate_cherry",
    "plant_type": "predefined",  # "predefined" o "custom"
    "humidity_min": 60,
    "humidity_max": 80,
    "watering_interval": 8,
    "water_amount": 200,
    "auto_watering": False
}

# Plantas personalizadas guardadas
custom_plants = {}


class DeviceCommand(BaseModel):
    state: bool


class SensorData(BaseModel):
    soilHumidity: int
    waterLevel: int


class CustomPlant(BaseModel):
    name: str
    humidity_min: int
    humidity_max: int
    watering_interval: int
    water_amount: int
    description: Optional[str] = ""


class ActiveConfig(BaseModel):
    plant_id: str
    plant_type: str
    auto_watering: bool


# Funciones para cargar y guardar datos
def load_config():
    global current_config
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                current_config = json.load(f)
        except:
            pass


def save_config():
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(current_config, f, indent=2, ensure_ascii=False)


def load_custom_plants():
    global custom_plants
    if os.path.exists(CUSTOM_PLANTS_FILE):
        try:
            with open(CUSTOM_PLANTS_FILE, 'r', encoding='utf-8') as f:
                custom_plants = json.load(f)
        except:
            custom_plants = {}


def save_custom_plants():
    with open(CUSTOM_PLANTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(custom_plants, f, indent=2, ensure_ascii=False)


# Cargar datos al iniciar
load_config()
load_custom_plants()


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


# API: obtener plantas predeterminadas
@app.get("/plants/predefined")
def get_predefined_plants():
    return PREDEFINED_PLANTS


# API: obtener plantas personalizadas
@app.get("/plants/custom")
def get_custom_plants():
    return custom_plants


# API: crear nueva planta personalizada
@app.post("/plants/custom")
def create_custom_plant(plant: CustomPlant):
    plant_id = f"custom_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    custom_plants[plant_id] = {
        "name": plant.name,
        "humidity_min": plant.humidity_min,
        "humidity_max": plant.humidity_max,
        "watering_interval": plant.watering_interval,
        "water_amount": plant.water_amount,
        "description": plant.description,
        "created_at": datetime.now().isoformat()
    }
    save_custom_plants()
    return {"status": "success", "plant_id": plant_id, "plant": custom_plants[plant_id]}


# API: eliminar planta personalizada
@app.delete("/plants/custom/{plant_id}")
def delete_custom_plant(plant_id: str):
    if plant_id in custom_plants:
        del custom_plants[plant_id]
        save_custom_plants()

        # Si era la planta activa, cambiar a predeterminada
        if current_config.get("plant_id") == plant_id:
            current_config["plant_id"] = "tomate_cherry"
            current_config["plant_type"] = "predefined"
            update_config_from_plant("tomate_cherry", "predefined")
            save_config()

        return {"status": "success", "message": "Planta eliminada"}
    return {"status": "error", "message": "Planta no encontrada"}


# API: obtener configuración completa actual
@app.get("/config")
def get_config():
    config_data = current_config.copy()

    # Agregar nombre de la planta
    if current_config["plant_type"] == "predefined":
        if current_config["plant_id"] in PREDEFINED_PLANTS:
            config_data["plant_name"] = PREDEFINED_PLANTS[current_config["plant_id"]]["name"]
    else:
        if current_config["plant_id"] in custom_plants:
            config_data["plant_name"] = custom_plants[current_config["plant_id"]]["name"]

    return config_data


# API: activar una planta (predeterminada o personalizada)
@app.post("/config/activate")
def activate_plant(config: ActiveConfig):
    global current_config

    plant_id = config.plant_id
    plant_type = config.plant_type

    if plant_type == "predefined" and plant_id in PREDEFINED_PLANTS:
        update_config_from_plant(plant_id, "predefined")
    elif plant_type == "custom" and plant_id in custom_plants:
        update_config_from_plant(plant_id, "custom")
    else:
        return {"status": "error", "message": "Planta no encontrada"}

    current_config["auto_watering"] = config.auto_watering
    save_config()

    return {"status": "success", "config": current_config}


# API: actualizar solo el estado de auto_watering
@app.post("/config/auto-watering")
def set_auto_watering(cmd: DeviceCommand):
    global current_config
    current_config["auto_watering"] = cmd.state
    save_config()
    return {"status": "success", "auto_watering": cmd.state}


def update_config_from_plant(plant_id: str, plant_type: str):
    global current_config

    if plant_type == "predefined" and plant_id in PREDEFINED_PLANTS:
        plant = PREDEFINED_PLANTS[plant_id]
    elif plant_type == "custom" and plant_id in custom_plants:
        plant = custom_plants[plant_id]
    else:
        return

    current_config["plant_id"] = plant_id
    current_config["plant_type"] = plant_type
    current_config["humidity_min"] = plant["humidity_min"]
    current_config["humidity_max"] = plant["humidity_max"]
    current_config["watering_interval"] = plant["watering_interval"]
    current_config["water_amount"] = plant["water_amount"]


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
            max-width: 1200px;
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

        .tabs {
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
        }

        .tab-button {
            flex: 1;
            padding: 15px;
            background: white;
            border: none;
            border-radius: 10px;
            font-size: 1.1em;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.1);
        }

        .tab-button:hover {
            transform: translateY(-2px);
            box-shadow: 0 7px 20px rgba(0, 0, 0, 0.15);
        }

        .tab-button.active {
            background: linear-gradient(135deg, #3498db 0%, #2980b9 100%);
            color: white;
        }

        .tab-content {
            display: none;
        }

        .tab-content.active {
            display: block;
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
            flex: 1;
            background: linear-gradient(135deg, #2ecc71 0%, #27ae60 100%);
            color: white;
        }

        .btn-on:hover:not(:disabled) {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(46, 204, 113, 0.4);
        }

        .btn-off {
            flex: 1;
            background: linear-gradient(135deg, #e74c3c 0%, #c0392b 100%);
            color: white;
        }

        .btn-off:hover:not(:disabled) {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(231, 76, 60, 0.4);
        }

        .btn-primary {
            width: 100%;
            background: linear-gradient(135deg, #3498db 0%, #2980b9 100%);
            color: white;
        }

        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(52, 152, 219, 0.4);
        }

        .btn-danger {
            background: linear-gradient(135deg, #e74c3c 0%, #c0392b 100%);
            color: white;
            padding: 8px 15px;
            font-size: 0.9em;
        }

        .btn-danger:hover {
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

        .alert-success {
            background: #d4edda;
            border-left-color: #28a745;
            color: #155724;
        }

        .plant-selector {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }

        .plant-card {
            background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
            padding: 20px;
            border-radius: 12px;
            cursor: pointer;
            transition: all 0.3s ease;
            border: 3px solid transparent;
            position: relative;
        }

        .plant-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 8px 20px rgba(0, 0, 0, 0.15);
        }

        .plant-card.selected {
            border-color: #3498db;
            background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%);
        }

        .plant-card.active {
            border-color: #2ecc71;
            background: linear-gradient(135deg, #d4edda 0%, #c3e6cb 100%);
        }

        .plant-card h3 {
            color: #2c3e50;
            margin-bottom: 10px;
            font-size: 1.2em;
        }

        .plant-card p {
            color: #7f8c8d;
            font-size: 0.9em;
            margin-bottom: 10px;
        }

        .plant-specs {
            font-size: 0.85em;
            color: #34495e;
            background: white;
            padding: 10px;
            border-radius: 8px;
            margin-top: 10px;
        }

        .plant-badge {
            position: absolute;
            top: 10px;
            right: 10px;
            background: #2ecc71;
            color: white;
            padding: 5px 10px;
            border-radius: 20px;
            font-size: 0.75em;
            font-weight: bold;
        }

        .delete-btn {
            position: absolute;
            top: 10px;
            left: 10px;
            background: #e74c3c;
            color: white;
            border: none;
            width: 30px;
            height: 30px;
            border-radius: 50%;
            cursor: pointer;
            font-size: 1.2em;
            display: flex;
            align-items: center;
            justify-content: center;
            opacity: 0;
            transition: opacity 0.3s ease;
        }

        .plant-card:hover .delete-btn {
            opacity: 1;
        }

        .form-group {
            margin-bottom: 20px;
        }

        .form-group label {
            display: block;
            margin-bottom: 8px;
            color: #2c3e50;
            font-weight: 600;
        }

        .form-group input, .form-group textarea {
            width: 100%;
            padding: 12px;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            font-size: 1em;
            transition: border 0.3s ease;
        }

        .form-group textarea {
            resize: vertical;
            min-height: 80px;
        }

        .form-group input:focus, .form-group textarea:focus {
            outline: none;
            border-color: #3498db;
        }

        .form-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
        }

        .toggle-switch {
            display: flex;
            align-items: center;
            gap: 10px;
            margin: 20px 0;
        }

        .switch {
            position: relative;
            display: inline-block;
            width: 60px;
            height: 34px;
        }

        .switch input {
            opacity: 0;
            width: 0;
            height: 0;
        }

        .slider {
            position: absolute;
            cursor: pointer;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background-color: #ccc;
            transition: .4s;
            border-radius: 34px;
        }

        .slider:before {
            position: absolute;
            content: "";
            height: 26px;
            width: 26px;
            left: 4px;
            bottom: 4px;
            background-color: white;
            transition: .4s;
            border-radius: 50%;
        }

        input:checked + .slider {
            background-color: #2ecc71;
        }

        input:checked + .slider:before {
            transform: translateX(26px);
        }

        .config-summary {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 12px;
            margin-top: 20px;
        }

        .config-summary h3 {
            margin-bottom: 15px;
        }

        .config-summary p {
            margin: 5px 0;
            font-size: 0.95em;
        }

        .section-divider {
            border-top: 2px solid #e0e0e0;
            margin: 30px 0;
        }

        .section-title {
            font-size: 1.5em;
            color: #2c3e50;
            margin-bottom: 15px;
            font-weight: 600;
        }

        .empty-state {
            text-align: center;
            padding: 40px;
            color: #95a5a6;
        }

        .empty-state .icon {
            font-size: 4em;
            margin-bottom: 15px;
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

            .tabs {
                flex-direction: column;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🌱 Invernadero Automático</h1>
            <p class="subtitle">Sistema de Monitoreo y Control Inteligente</p>
        </header>

        <div class="tabs">
            <button class="tab-button active" onclick="switchTab('monitoring')">
                📊 Monitoreo
            </button>
            <button class="tab-button" onclick="switchTab('config')">
                ⚙️ Configuración
            </button>
        </div>

        <!-- TAB: MONITOREO -->
        <div id="tab-monitoring" class="tab-content active">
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

            <!-- Resumen de Configuración Actual -->
            <div class="card">
                <div class="config-summary">
                    <h3>🌿 Configuración Actual</h3>
                    <p>🪴 <strong>Planta:</strong> <span id="summaryPlant">--</span></p>
                    <p>💧 <strong>Humedad objetivo:</strong> <span id="summaryHumidity">--</span></p>
                    <p>⏱️ <strong>Intervalo de riego:</strong> <span id="summaryInterval">--</span></p>
                    <p>💦 <strong>Cantidad de agua:</strong> <span id="summaryAmount">--</span></p>
                    <p>🤖 <strong>Riego automático:</strong> <span id="summaryAuto">--</span></p>
                </div>
            </div>

            <div class="last-update">
                Última actualización: <span id="lastUpdate">--:--:--</span>
            </div>
        </div>

        <!-- TAB: CONFIGURACIÓN -->
        <div id="tab-config" class="tab-content">
            <!-- Plantas Predeterminadas -->
            <div class="card">
                <h2 class="section-title">🌱 Plantas Predeterminadas</h2>
                <div class="plant-selector" id="predefinedPlants">
                    <!-- Se llenará dinámicamente -->
                </div>
            </div>

            <div class="section-divider"></div>

            <!-- Plantas Personalizadas -->
            <div class="card">
                <h2 class="section-title">✨ Mis Plantas Personalizadas</h2>
                <div class="plant-selector" id="customPlants">
                    <!-- Se llenará dinámicamente -->
                </div>
                <div id="emptyCustom" class="empty-state" style="display: none;">
                    <div class="icon">🌿</div>
                    <p>No tienes plantas personalizadas aún</p>
                    <p style="font-size: 0.9em;">Crea una usando el formulario de abajo</p>
                </div>
            </div>

            <div class="section-divider"></div>

            <!-- Formulario para Nueva Planta -->
            <div class="card">
                <div class="card-title">
                    <span class="icon">➕</span>
                    Crear Nueva Planta Personalizada
                </div>

                <div class="form-group">
                    <label>Nombre de la Planta *</label>
                    <input type="text" id="customName" placeholder="Ej: Mi Albahaca Especial">
                </div>

                <div class="form-group">
                    <label>Descripción (opcional)</label>
                    <textarea id="customDescription" placeholder="Notas sobre tu planta..."></textarea>
                </div>

                <div class="form-grid">
                    <div class="form-group">
                        <label>Humedad Mínima (%) *</label>
                        <input type="number" id="customHumidityMin" min="0" max="100" value="50">
                    </div>

                    <div class="form-group">
                        <label>Humedad Máxima (%) *</label>
                        <input type="number" id="customHumidityMax" min="0" max="100" value="70">
                    </div>

                    <div class="form-group">
                        <label>Intervalo de Riego (horas) *</label>
                        <input type="number" id="customInterval" min="1" max="72" value="12">
                    </div>

                    <div class="form-group">
                        <label>Cantidad de Agua (ml) *</label>
                        <input type="number" id="customAmount" min="50" max="1000" value="200">
                    </div>
                </div>

                <button class="btn-primary" onclick="saveNewPlant()">
                    💾 Guardar Nueva Planta
                </button>

                <div id="formAlert" style="margin-top: 15px;"></div>
            </div>

            <!-- Control de Riego Automático -->
            <div class="card">
                <div class="card-title">
                    <span class="icon">🤖</span>
                    Riego Automático
                </div>
                <p style="color: #666; margin-bottom: 15px;">
                    Activa esta opción para que el sistema riegue automáticamente según la configuración de tu planta.
                </p>
                <div class="toggle-switch">
                    <label class="switch">
                        <input type="checkbox" id="autoWatering" onchange="toggleAutoWatering()">
                        <span class="slider"></span>
                    </label>
                    <span style="color: #2c3e50; font-weight: 600;" id="autoWateringLabel">Desactivado</span>
                </div>
            </div>
        </div>
    </div>

    <script>
        let predefinedPlants = {};
        let customPlants = {};
        let currentConfig = {};

        // Cambiar entre tabs
        function switchTab(tabName) {
            document.querySelectorAll('.tab-button').forEach(btn => {
                btn.classList.remove('active');
            });
            document.querySelectorAll('.tab-content').forEach(content => {
                content.classList.remove('active');
            });

            event.target.classList.add('active');
            document.getElementById(`tab-${tabName}`).classList.add('active');

            if (tabName === 'config') {
                loadAllPlants();
            }
        }

        // Cargar todas las plantas
        async function loadAllPlants() {
            await Promise.all([
                loadPredefinedPlants(),
                loadCustomPlants(),
                loadCurrentConfig()
            ]);
        }

        // Cargar plantas predeterminadas
        async function loadPredefinedPlants() {
            try {
                const res = await fetch('/plants/predefined');
                predefinedPlants = await res.json();

                const container = document.getElementById('predefinedPlants');
                container.innerHTML = '';

                for (const [key, plant] of Object.entries(predefinedPlants)) {
                    const isActive = currentConfig.plant_id === key && currentConfig.plant_type === 'predefined';
                    const card = document.createElement('div');
                    card.className = `plant-card ${isActive ? 'active' : ''}`;
                    card.onclick = () => activatePlant(key, 'predefined');
                    card.innerHTML = `
                        ${isActive ? '<div class="plant-badge">✓ ACTIVA</div>' : ''}
                        <h3>${plant.name}</h3>
                        <p>${plant.description}</p>
                        <div class="plant-specs">
                            💧 Humedad: ${plant.humidity_min}-${plant.humidity_max}%<br>
                            ⏱️ Riego cada ${plant.watering_interval}h<br>
                            💦 ${plant.water_amount}ml por ciclo
                        </div>
                    `;
                    container.appendChild(card);
                }
            } catch (error) {
                console.error('Error al cargar plantas predeterminadas:', error);
            }
        }

        // Cargar plantas personalizadas
        async function loadCustomPlants() {
            try {
                const res = await fetch('/plants/custom');
                customPlants = await res.json();

                const container = document.getElementById('customPlants');
                const emptyState = document.getElementById('emptyCustom');
                container.innerHTML = '';

                const plantsArray = Object.entries(customPlants);

                if (plantsArray.length === 0) {
                    emptyState.style.display = 'block';
                    return;
                } else {
                    emptyState.style.display = 'none';
                }

                for (const [key, plant] of plantsArray) {
                    const isActive = currentConfig.plant_id === key && currentConfig.plant_type === 'custom';
                    const card = document.createElement('div');
                    card.className = `plant-card ${isActive ? 'active' : ''}`;
                    card.onclick = (e) => {
                        if (!e.target.classList.contains('delete-btn')) {
                            activatePlant(key, 'custom');
                        }
                    };
                    card.innerHTML = `
                        <button class="delete-btn" onclick="event.stopPropagation(); deletePlant('${key}')">×</button>
                        ${isActive ? '<div class="plant-badge">✓ ACTIVA</div>' : ''}
                        <h3>${plant.name}</h3>
                        <p>${plant.description || 'Sin descripción'}</p>
                        <div class="plant-specs">
                            💧 Humedad: ${plant.humidity_min}-${plant.humidity_max}%<br>
                            ⏱️ Riego cada ${plant.watering_interval}h<br>
                            💦 ${plant.water_amount}ml por ciclo
                        </div>
                    `;
                    container.appendChild(card);
                }
            } catch (error) {
                console.error('Error al cargar plantas personalizadas:', error);
            }
        }

        // Activar una planta
        async function activatePlant(plantId, plantType) {
            try {
                const autoWatering = document.getElementById('autoWatering').checked;

                const res = await fetch('/config/activate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        plant_id: plantId,
                        plant_type: plantType,
                        auto_watering: autoWatering
                    })
                });

                if (res.ok) {
                    await loadAllPlants();
                    updateConfigSummary();
                    showAlert('formAlert', '✅ Configuración actualizada correctamente', 'success');
                }
            } catch (error) {
                console.error('Error al activar planta:', error);
                showAlert('formAlert', '❌ Error al actualizar configuración', 'danger');
            }
        }

        // Guardar nueva planta personalizada
        async function saveNewPlant() {
            const name = document.getElementById('customName').value.trim();
            const description = document.getElementById('customDescription').value.trim();
            const humidityMin = parseInt(document.getElementById('customHumidityMin').value);
            const humidityMax = parseInt(document.getElementById('customHumidityMax').value);
            const interval = parseInt(document.getElementById('customInterval').value);
            const amount = parseInt(document.getElementById('customAmount').value);

            // Validaciones
            if (!name) {
                showAlert('formAlert', '⚠️ Por favor ingresa un nombre para tu planta', 'danger');
                return;
            }

            if (humidityMin >= humidityMax) {
                showAlert('formAlert', '⚠️ La humedad mínima debe ser menor que la máxima', 'danger');
                return;
            }

            try {
                const res = await fetch('/plants/custom', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        name: name,
                        description: description,
                        humidity_min: humidityMin,
                        humidity_max: humidityMax,
                        watering_interval: interval,
                        water_amount: amount
                    })
                });

                if (res.ok) {
                    const data = await res.json();
                    showAlert('formAlert', `✅ Planta "${name}" creada correctamente`, 'success');

                    // Limpiar formulario
                    document.getElementById('customName').value = '';
                    document.getElementById('customDescription').value = '';
                    document.getElementById('customHumidityMin').value = 50;
                    document.getElementById('customHumidityMax').value = 70;
                    document.getElementById('customInterval').value = 12;
                    document.getElementById('customAmount').value = 200;

                    // Recargar plantas
                    await loadCustomPlants();

                    // Activar automáticamente la nueva planta
                    await activatePlant(data.plant_id, 'custom');
                }
            } catch (error) {
                console.error('Error al guardar planta:', error);
                showAlert('formAlert', '❌ Error al guardar la planta', 'danger');
            }
        }

        // Eliminar planta personalizada
        async function deletePlant(plantId) {
            if (!confirm('¿Estás seguro de que quieres eliminar esta planta?')) {
                return;
            }

            try {
                const res = await fetch(`/plants/custom/${plantId}`, {
                    method: 'DELETE'
                });

                if (res.ok) {
                    showAlert('formAlert', '✅ Planta eliminada correctamente', 'success');
                    await loadAllPlants();
                    updateConfigSummary();
                }
            } catch (error) {
                console.error('Error al eliminar planta:', error);
                showAlert('formAlert', '❌ Error al eliminar la planta', 'danger');
            }
        }

        // Toggle riego automático
        async function toggleAutoWatering() {
            const isChecked = document.getElementById('autoWatering').checked;

            try {
                await fetch('/config/auto-watering', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ state: isChecked })
                });

                document.getElementById('autoWateringLabel').textContent = 
                    isChecked ? 'Activado' : 'Desactivado';

                updateConfigSummary();
            } catch (error) {
                console.error('Error al cambiar riego automático:', error);
            }
        }

        // Cargar configuración actual
        async function loadCurrentConfig() {
            try {
                const res = await fetch('/config');
                currentConfig = await res.json();

                // Actualizar checkbox de auto watering
                const autoCheckbox = document.getElementById('autoWatering');
                if (autoCheckbox) {
                    autoCheckbox.checked = currentConfig.auto_watering || false;
                    document.getElementById('autoWateringLabel').textContent = 
                        currentConfig.auto_watering ? 'Activado' : 'Desactivado';
                }

                updateConfigSummary();
            } catch (error) {
                console.error('Error al cargar configuración:', error);
            }
        }

        // Actualizar resumen de configuración
        function updateConfigSummary() {
            const plantName = currentConfig.plant_name || 'No configurada';

            document.getElementById('summaryPlant').textContent = plantName;
            document.getElementById('summaryHumidity').textContent = 
                `${currentConfig.humidity_min}% - ${currentConfig.humidity_max}%`;
            document.getElementById('summaryInterval').textContent = 
                `${currentConfig.watering_interval} horas`;
            document.getElementById('summaryAmount').textContent = 
                `${currentConfig.water_amount} ml`;
            document.getElementById('summaryAuto').textContent = 
                currentConfig.auto_watering ? '✅ Activado' : '❌ Desactivado';
        }

        // Mostrar alertas
        function showAlert(elementId, message, type) {
            const alertClass = type === 'success' ? 'alert-success' : type === 'danger' ? 'alert-danger' : 'alert';
            const element = document.getElementById(elementId);
            if (element) {
                element.innerHTML = `<div class="alert ${alertClass}">${message}</div>`;

                setTimeout(() => {
                    element.innerHTML = '';
                }, 5000);
            }
        }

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
                if (currentConfig.humidity_min && currentConfig.humidity_max) {
                    if (humidity < currentConfig.humidity_min) {
                        humidityAlert.innerHTML = '<div class="alert alert-danger">⚠️ Humedad baja - Se requiere riego</div>';
                    } else if (humidity > currentConfig.humidity_max) {
                        humidityAlert.innerHTML = '<div class="alert">ℹ️ Humedad alta - Riego no necesario</div>';
                    } else {
                        humidityAlert.innerHTML = '<div class="alert alert-success">✅ Humedad óptima</div>';
                    }
                } else {
                    if (humidity < 30) {
                        humidityAlert.innerHTML = '<div class="alert alert-danger">⚠️ Humedad baja - Se requiere riego</div>';
                    } else if (humidity > 80) {
                        humidityAlert.innerHTML = '<div class="alert">ℹ️ Humedad alta - Riego no necesario</div>';
                    } else {
                        humidityAlert.innerHTML = '';
                    }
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

        // Inicialización
        loadCurrentConfig();
        setInterval(updateSensors, 2000);
        updateSensors();
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html_content)