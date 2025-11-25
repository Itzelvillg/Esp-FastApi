# archivo: api_led_web.py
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

led_state = False

class LedCommand(BaseModel):
    state: bool

# API: obtener estado
@app.get("/led")
def get_led():
    return {"led": led_state}

# API: cambiar estado
@app.post("/led")
def set_led(cmd: LedCommand):
    global led_state
    led_state = cmd.state
    return {"led": led_state}

# Página HTML
@app.get("/", response_class=HTMLResponse)
def home():
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Control de LED</title>
        <style>
            body { font-family: Arial; text-align: center; margin-top: 50px; }
            button { padding: 20px; font-size: 20px; margin: 10px; border-radius: 10px; cursor: pointer; }
        </style>
    </head>
    <body>
        <h1>Control de LED</h1>
        <p>Estado actual: <span id="status">Desconocido</span></p>
        <button onclick="toggle(true)">ENCENDER</button>
        <button onclick="toggle(false)">APAGAR</button>

        <script>
            async function updateStatus() {
                const res = await fetch('/led');
                const data = await res.json();
                document.getElementById('status').innerText = data.led ? 'ENCENDIDO' : 'APAGADO';
            }

            async function toggle(state) {
                await fetch('/led', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ state: state })
                });
                updateStatus();
            }

            // Actualiza estado cada 2s
            setInterval(updateStatus, 2000);
            updateStatus();
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)
