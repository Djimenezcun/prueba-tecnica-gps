# simulator.py
import time
import requests
import math
from datetime import datetime, timezone

# URL de nuestro backend de FastAPI
URL = "http://127.0.0.1:8000/gps"

print("🚀 Iniciando Simulador de Telemetría GPS en Bogotá... (Presiona CTRL+C para detener)\n")

# Coordenada céntrica de Bogotá, Colombia
base_lat = 4.6097
base_lng = -74.0817

# Definimos un radio máximo de movimiento para que no se salgan de la ciudad (aprox 5-8 km)
RADIO_MAXIMO = 0.05 

contador_pasos = 0

try:
    while True:
        now_str = datetime.now(timezone.utc).isoformat()
        contador_pasos += 1
        
        # --- 1. VEHÍCULOS EN MOVIMIENTO (Oscilan dentro de Bogotá) ---
        
        # VH-MOVIL-01: Se mueve en un ciclo Norte-Sur dentro del límite de la ciudad
        lat_mov1 = base_lat + (RADIO_MAXIMO * math.sin(contador_pasos * 0.1))
        payload_mov1 = {
            "vehicle_id": "VH-MOVIL-01",
            "lat": lat_mov1,
            "lng": base_lng,
            "timestamp": now_str
        }
        
        # VH-MOVIL-02: Se mueve haciendo una ruta en diagonal (Noreste - Suroeste)
        lat_mov2 = base_lat + (RADIO_MAXIMO * math.sin(contador_pasos * 0.08))
        lng_mov2 = base_lng + (RADIO_MAXIMO * math.cos(contador_pasos * 0.08))
        payload_mov2 = {
            "vehicle_id": "VH-MOVIL-02",
            "lat": lat_mov2,
            "lng": lng_mov2,
            "timestamp": now_str
        }
        
        # --- 2. VEHÍCULOS DETENIDOS (Estáticos en puntos clave de Bogotá) ---
        
        # VH-MOVIL-03: Detenido en el centro
        payload_est1 = {
            "vehicle_id": "VH-MOVIL-03",
            "lat": base_lat,
            "lng": base_lng,
            "timestamp": now_str
        }
        
        # VH-MOVIL-04: Detenido cerca de Unicentro (Norte)
        payload_est2 = {
            "vehicle_id": "VH-MOVIL-04",
            "lat": base_lat + 0.04,
            "lng": base_lng + 0.01,
            "timestamp": now_str
        }

        # --- 3. VEHÍCULOS INTERMITENTES (Irán a "Sin señal") ---
        
        # VH-MOVIL-05: Transmite cerca de la Av. Eldorado y luego se apaga
        if contador_pasos <= 2:
            payload_off1 = {
                "vehicle_id": "VH-MOVIL-05",
                "lat": base_lat + 0.01,
                "lng": base_lng - 0.03,
                "timestamp": now_str
            }
            try: requests.post(URL, json=payload_off1)
            except: pass

        # VH-MOVIL-06: Transmite cerca de Kennedy (Sur) y luego se apaga
        if contador_pasos <= 2:
            payload_off2 = {
                "vehicle_id": "VH-MOVIL-06",
                "lat": base_lat - 0.04,
                "lng": base_lng - 0.02,
                "timestamp": now_str
            }
            try: requests.post(URL, json=payload_off2)
            except: pass


        # --- ENVIAR RÁFAGA CONTINUA AL BACKEND ---
        try:
            res_m1 = requests.post(URL, json=payload_mov1)
            res_m2 = requests.post(URL, json=payload_mov2)
            res_e1 = requests.post(URL, json=payload_est1)
            res_e2 = requests.post(URL, json=payload_est2)
            
            print(f"⏱️ [{datetime.now().strftime('%H:%M:%S')}] Telemetría enviada en Bogotá:")
            print(f"   -> VH-MOVIL-01 (Lat: {lat_mov1:.4f}) | VH-MOVIL-02 (Lng: {lng_mov2:.4f})")
        except Exception as e:
            print(f"❌ Error de conexión con la API: {e}")
            
        print("-" * 75)
        time.sleep(10)

except KeyboardInterrupt:
    print("\n🛑 Simulador detenido.")