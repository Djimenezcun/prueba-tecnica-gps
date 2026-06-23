# main.py
import json
import asyncio
from datetime import datetime, timezone
from fastapi import FastAPI, status, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="Sistema de Telemetría de Flotas GPS - SSE Real-Time")

# --- 1. BASE DE DATOS EN MEMORIA (RAM) ---
# Aquí se almacena el historial de posiciones de cada vehículo
gps_store = {}

# --- 2. CONFIGURACIÓN DE CORS ---
# Permite que el Frontend lea los datos sin bloqueos de seguridad del navegador
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 3. MANEJADOR DE EXCEPCIONES PARA STRICT 400 BAD REQUEST ---
# Cumple con la rúbrica: Transforma el error 422 de FastAPI en un código 400
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    if errors:
        first_error = errors[0]
        campo = " -> ".join([str(loc) for loc in first_error.get("loc", []) if loc != "body"])
        mensaje = first_error.get("msg", "Error de validación")
        error_msg = f"Error en campo '{campo}': {mensaje}"
    else:
        error_msg = "Mensaje de validación: Payload inválido"

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"message": error_msg}
    )

# --- 4. MODELO DE DATOS DE VALIDACIÓN (Pydantic) ---
class GPSPayload(BaseModel):
    vehicle_id: str = Field(..., min_length=1, description="Obligatorio, no vacío")
    lat: float = Field(..., ge=-90.0, le=90.0, description="Rango requerido de -90 a 90")
    lng: float = Field(..., ge=-180.0, le=180.0, description="Rango requerido de -180 a 180")
    timestamp: datetime

# --- 5. FUNCIÓN CENTRALIZADA PARA EL CÁLCULO DE ESTADOS ---
def get_vehicles_status():
    vehicle_list = []
    now = datetime.now(timezone.utc)
    
    for vehicle_id, tracking_history in gps_store.items():
        if not tracking_history:
            continue
            
        last_position = tracking_history[-1]
        last_seen = last_position["timestamp"].replace(tzinfo=timezone.utc)
        time_diff_seconds = (now - last_seen).total_seconds()
        
        # Regla 1: Sin señal -> Más de 2 minutos (120 segundos) sin reportar
        if time_diff_seconds > 120:
            status_text = "Sin señal"
        else:
            # Filtramos posiciones recibidas en el último minuto (60 segundos)
            recent_positions = [
                pos for pos in tracking_history 
                if (now - pos["timestamp"].replace(tzinfo=timezone.utc)).total_seconds() <= 60
            ]
            
            if len(recent_positions) > 1:
                first_rec = recent_positions[0]
                last_rec = recent_positions[-1]
                
                # Distancia euclidiana con umbral para evitar falsos positivos por ruido de GPS
                distance = ((last_rec["lat"] - first_rec["lat"])**2 + (last_rec["lng"] - first_rec["lng"])**2)**0.5
                
                if distance > 0.0001:
                    status_text = "En movimiento"
                else:
                    status_text = "Detenido"
            else:
                status_text = "Detenido"

        vehicle_list.append({
            "vehicle_id": vehicle_id,
            "last_lat": last_position["lat"],
            "last_lng": last_position["lng"],
            "last_seen": last_seen.isoformat(),
            "status": status_text
        })
        
    return vehicle_list

# --- 6. ENDPOINTS DE LA API ---

@app.get("/", status_code=status.HTTP_200_OK)
def root():
    return {"message": "API de Telemetría GPS activa"}

@app.post("/gps", status_code=status.HTTP_201_CREATED)
async def receive_gps(payload: GPSPayload):
    """ESCENARIO: POST /gps -> 201 Coordenada almacenada"""
    data = payload.dict()
    vehicle_id = data["vehicle_id"]
    
    if vehicle_id not in gps_store:
        gps_store[vehicle_id] = []
        
    gps_store[vehicle_id].append(data)
    
    # Control de fuga de memoria (mantiene un historial óptimo de 20 registros por carro)
    if len(gps_store[vehicle_id]) > 20:
        gps_store[vehicle_id].pop(0)
        
    return {"message": "Coordenada almacenada"}

@app.get("/vehicles", status_code=status.HTTP_200_OK)
async def get_vehicles():
    """ESCENARIO: GET /vehicles -> 200 Lista de estados"""
    return get_vehicles_status()

@app.get("/vehicles/{vehicle_id}", status_code=status.HTTP_200_OK)
async def get_vehicle_by_id(vehicle_id: str):
    """ESCENARIO: GET /vehicles/:id -> 200 Detalle o 404 No encontrado"""
    all_vehicles = get_vehicles_status()
    for v in all_vehicles:
        if v["vehicle_id"] == vehicle_id:
            return v
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehículo no encontrado")

@app.delete("/vehicles/{vehicle_id}", status_code=status.HTTP_200_OK)
async def delete_vehicle(vehicle_id: str):
    """ESCENARIO: DELETE /vehicles/:id -> 200 Eliminado o 404"""
    if vehicle_id in gps_store:
        del gps_store[vehicle_id]
        return {"message": f"Vehículo {vehicle_id} eliminado correctamente"}
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehículo no encontrado")

# --- 7. BONUS: TRANSMISIÓN EN TIEMPO REAL (SSE STREAM) ---
@app.get("/vehicles/stream")
async def stream_vehicles_status():
    """Streaming nativo en tiempo real empujado al mapa cada 2 segundos"""
    async def event_generator():
        while True:
            vehicles_data = get_vehicles_status() 
            yield f"data: {json.dumps(vehicles_data)}\n\n"
            await asyncio.sleep(2)