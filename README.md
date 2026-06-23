# Sistema de Telemetría de Flotas GPS en Tiempo Real
## Estructura del Proyecto

##```text
prueba-tecnica-gps/
│
├── venv/                  # Entorno virtual aislado de Python (Local)
├── main.py                # Servidor Backend asíncrono (FastAPI)
├── simulator.py           # Script autónomo de simulación de flotas GPS
├── index.html             # Panel de Control interactivo (MDBootstrap + Leaflet)
├── .gitignore             # Archivos excluidos del repositorio Git
└── README.md              # Documentación técnica del proyecto



Backend asíncrono y panel de control interactivo diseñado para el monitoreo y georreferenciación de vehículos en tiempo real sobre la cobertura urbana de Bogotá D.C., utilizando una arquitectura orientada a eventos con **Server-Sent Events (SSE)**.

---

## Arquitectura seleccionada

Se seleccionó un stack compuesto por **FastAPI (Python)** en el backend y **MDBootstrap 5 + Leaflet.js (JavaScript nativo)** en el frontend debido a los siguientes fundamentos de ingeniería:

1. **Protocolo Unidireccional Eficiente (SSE):** Para un sistema de monitoreo donde el cliente es un oyente pasivo, SSE (`text/event-stream`) es superior a WebSockets ya que opera nativamente sobre HTTP, consume menos recursos de red y CPU, y cuenta con reconexión automática integrada en el navegador (`EventSource`).
2. **Gestión de Baja Latencia y Concurrencia:** FastAPI procesa solicitudes de forma asíncrona, permitiendo recibir ráfagas masivas de coordenadas de telemetría e ingresarlas en memoria RAM (`dict`) en tiempo constante $O(1)$ sin bloquear el bucle de eventos principal.
3. **Control Semantico Requerido:** Se implementó un interceptor global de excepciones de validación para mutar las respuestas nativas de FastAPI y garantizar estrictamente el retorno de códigos `400 Bad Request` con descripciones de campos, tal como exige la rúbrica del cliente.

 Instrucciones para correr el proyecto localmente 
### En Windows (PowerShell / CMD)

```bash
# 1. Crear y activar el entorno virtual de Python
python -m venv venv
.\venv\Scripts\activate

# 2. Iniciar el Servidor Backend 
uvicorn main:app --reload

# 3. Iniciar el simulador GPS
python simulator.py

### macOS / Linux
# 1. Crear y activar el entorno virtual de Python
python3 -m venv venv
source venv/bin/activate

# 2. Instalar todas las dependencias del ecosistema
pip install fastapi uvicorn pydantic requests

# 3. Iniciar el Servidor Backend y luego el Simulador
uvicorn main:app --reload
python3 simulator.py


## Variables de Entorno y Configuración Avanzada

## Configuración Futura 

Para una transición transparente hacia un entorno de producción (Staging/Production), el sistema fue diseñado pensando en la inyección de variables de entorno (`.env`) para configurar:
* `DATABASE_URL`: Conexión directa hacia instancias persistentes (ej. PostgreSQL o Redis para alta velocidad de lectura en telemetría).
* `CORS_ORIGINS`: Restringir el acceso de orígenes cruzados únicamente al dominio certificado del Frontend corporativo en lugar de `*`.
* `UPDATE_INTERVAL`: Parametrización del retraso de refresco del flujo asíncrono (actualmente en 2 segundos).