# Plan de Implementación - Sistema de Balanceador de Carga

## 🎯 Requisitos del Sistema
1. **Límite de CPU al 85%**: Los servidores rechazarán nuevas peticiones cuando alcancen 85% de uso
2. **Tipos de request**: Registrar si es CPU-intensive, IO-intensive o Mixed
3. **Script bash parametrizable**: Variable para seleccionar algoritmo de balanceo
4. **Logs estructurados**: JSON one-line para análisis con pandas
5. **Métricas**: Throughput, latencia media, utilización del sistema

## 📋 Plan de Implementación

### 1️⃣ **Servidor Python con Control de CPU** (`server/server.py`)

**Características principales:**
- Monitor de CPU con psutil
- Rechazar peticiones cuando CPU > 85%
- HTTP 503 cuando está sobrecargado
- SimPy para simular procesamiento según tipo de request
- Logs con tipo de request y estado del servidor

**Estructura de logs del servidor:**
```json
{
  "request_id": "uuid",
  "server_id": 1,
  "request_type": "cpu_intensive",
  "timestamp": "2025-09-28T10:00:00Z",
  "event": "received|rejected|completed",
  "cpu_usage": 78.5,
  "queue_length": 5,
  "processing_time": 2.3
}
```

### 2️⃣ **Cliente con Tipos de Request** (`client/client.py`)

**Generador de tráfico con:**
- 30% CPU-intensive (delay corto, alto CPU)
- 50% IO-intensive (delay largo, bajo CPU)  
- 20% Mixed (delay medio)
- Campo "request_type" en el JSON enviado

**Estructura del request:**
```json
{
  "request_id": "uuid",
  "message": "data",
  "request_type": "cpu_intensive",
  "estimated_processing_time": 2.5,
  "client_timestamp": "2025-09-28T10:00:00Z"
}
```

### 3️⃣ **Actualizar metadata del balanceador**

Agregar campo `request_type` a la estructura Content en Rust:
```rust
pub struct Content {
    // campos existentes...
    pub request_type: Option<String>,
}
```

### 4️⃣ **Docker Compose con Límites**

```yaml
services:
  server1:
    build: ./server
    environment:
      - SERVER_ID=1
      - CPU_THRESHOLD=85
    deploy:
      resources:
        limits:
          cpus: '1.0'
          memory: 1024M
    volumes:
      - ./logs:/app/logs
```

### 5️⃣ **Script Bash Parametrizable** (`run_experiment.sh`)

```bash
#!/bin/bash

# Variables de configuración
POLICY=${1:-"RoundRobin"}  # Parámetro: Random, RoundRobin, LeastQueue
LOAD=${2:-"medium"}         # Parámetro: low, medium, high
DURATION=${3:-300}          # Duración en segundos

echo "Ejecutando experimento: Policy=$POLICY, Load=$LOAD"

# 1. Actualizar config.yaml del balanceador
sed -i "s/method: .*/method: \"$POLICY\"/" balancer/config.yaml

# 2. Levantar sistema
docker-compose down
docker-compose up -d

# 3. Esperar estabilización
sleep 10

# 4. Ejecutar cliente con carga específica
docker exec client python client.py --load $LOAD --duration $DURATION

# 5. Recolectar logs
mkdir -p results/${POLICY}_${LOAD}
cp -r logs/* results/${POLICY}_${LOAD}/

# 6. Análisis
python analysis/metrics.py --input results/${POLICY}_${LOAD} --output reports/
```

### 6️⃣ **Sistema de Monitoreo de CPU**

**En el servidor (`server/cpu_monitor.py`):**
```python
import psutil
import threading

class CPUMonitor:
    def __init__(self, threshold=85):
        self.threshold = threshold
        self.current_usage = 0
        self.is_overloaded = False
        self._start_monitoring()
    
    def _start_monitoring(self):
        # Thread que actualiza CPU cada segundo
        pass
    
    def can_accept_request(self):
        return not self.is_overloaded
```

### 7️⃣ **Análisis de Métricas Extendido** (`analysis/metrics.py`)

**Nuevas métricas a calcular:**
- Tasa de rechazo: Peticiones rechazadas por CPU alta
- Distribución por tipo de request
- CPU promedio por servidor
- Tiempos de respuesta por tipo de request

### 8️⃣ **Configuración Global** (`config.yaml`)

```yaml
simulation:
  duration: 300
  seed: 42

traffic:
  arrival_rate: 0.5
  request_types:
    cpu_intensive:
      probability: 0.3
      processing_time: [0.5, 1.5]
      cpu_usage: [70, 95]
    io_intensive:
      probability: 0.5
      processing_time: [2, 5]
      cpu_usage: [10, 30]
    mixed:
      probability: 0.2
      processing_time: [1, 3]
      cpu_usage: [40, 60]

servers:
  cpu_threshold: 85
  queue_max_size: 100
  monitoring_interval: 1  # segundos
```

## 🚀 Comandos de Ejecución

```bash
# Ejecutar con política específica
./run_experiment.sh RoundRobin low 60
./run_experiment.sh LeastQueue medium 300
./run_experiment.sh Random high 300

# Ejecutar todas las combinaciones
for policy in Random RoundRobin LeastQueue; do
  for load in low medium high; do
    ./run_experiment.sh $policy $load 300
    sleep 30  # pausa entre experimentos
  done
done

# Análisis comparativo
python analysis/compare_policies.py --input results/ --output report.pdf
```

## 📊 Visualizaciones Esperadas

1. **Gráfica de CPU vs Tiempo** por servidor
2. **Tasa de rechazo** por política
3. **Latencia por tipo de request**
4. **Throughput comparativo** entre políticas
5. **Distribución de carga** entre servidores

## ⏱️ Timeline para HOY

### Mañana (3 hrs)
- [ ] Servidor con monitor de CPU y límite 85%
- [ ] Cliente con tipos de request
- [ ] Sistema de logs JSON completo

### Tarde (4 hrs)
- [ ] Docker Compose con límites
- [ ] Script bash parametrizable
- [ ] Integración con balanceador
- [ ] Primeras pruebas

### Noche (2 hrs)
- [ ] Análisis con pandas
- [ ] Visualizaciones
- [ ] Ajustes finales

## 📁 Estructura de Directorios

```
distribuidos-trabalho1/
├── client/
│   ├── client.py           # Generador de requisiciones
│   ├── request_generator.py # Simulación con SimPy
│   └── Dockerfile
├── server/
│   ├── server.py           # Servidor con control CPU
│   ├── cpu_monitor.py      # Monitor de recursos
│   └── Dockerfile
├── balancer/               # Implementación en Rust (existente)
│   └── ...
├── logs/                   # Volumen compartido
│   ├── client_input/
│   ├── client_output/
│   ├── server_input/
│   └── server_output/
├── analysis/
│   ├── metrics.py          # Análisis con pandas
│   └── visualizations.py   # Gráficas
├── docker-compose.yml
├── config.yaml
└── run_experiment.sh
```

## ✅ Checklist de Implementación

- [ ] requirements.txt con dependencias
- [ ] Servidor Python con psutil para monitoreo
- [ ] Cliente con generación de tipos de request
- [ ] Sistema de logs JSON one-line
- [ ] Docker Compose con 3 servidores
- [ ] Script bash con parámetros
- [ ] Análisis de métricas
- [ ] Visualizaciones comparativas
- [ ] Documentación y README