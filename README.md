# Sistema de Balanceador de Carga - MC714 Trabajo 1

## 📋 Descripción

Sistema distribuido con balanceador de carga implementado con:
- **Balanceador**: Rust con Actix-web
- **Servidores**: Python con Flask y monitoreo de CPU
- **Cliente**: Python con SimPy para generación de tráfico
- **Análisis**: Pandas y Matplotlib para métricas

## 🚀 Características

- **3 Políticas de balanceo**: Random, Round Robin, Least Queue
- **Control de CPU**: Servidores rechazan requests cuando CPU > 85%
- **Tipos de requests**: CPU-intensive, IO-intensive, Mixed
- **Logs estructurados**: JSON one-line para análisis
- **Docker**: Contenedores con límites de recursos
- **Análisis automático**: Métricas de throughput, latencia, utilización

## 📁 Estructura del Proyecto

```
distribuidos-trabalho1/
├── balancer/          # Balanceador en Rust
├── server/            # Servidores Python
├── client/            # Cliente generador de carga
├── analysis/          # Scripts de análisis
├── logs/              # Logs JSON (generados)
├── results/           # Resultados de experimentos (generados)
├── reports/           # Visualizaciones (generadas)
├── compose.yml # Orquestación de contenedores
├── config.yaml        # Configuración global
├── run_experiment.sh  # Script para un experimento
└── run_all_experiments.sh # Script para todos los experimentos
```

## 🛠️ Instalación

### Requisitos
- Docker y Docker Compose
- Python 3.10+
- Rust (solo si se modifica el balanceador)

### Setup
```bash
# Instalar dependencias Python (para análisis local)
pip install -r requirements.txt

# Construir imágenes Docker
docker-compose build
```

## 🎯 Uso

### Ejecutar un experimento específico
```bash
# Sintaxis: ./run_experiment.sh [POLICY] [LOAD] [DURATION]
# POLICY: Random, RoundRobin, LeastQueue
# LOAD: low, medium, high
# DURATION: segundos

# Ejemplos:
./run_experiment.sh RoundRobin medium 60
./run_experiment.sh LeastQueue high 120
./run_experiment.sh Random low 30
```

### Ejecutar todos los experimentos
```bash
# Ejecuta todas las combinaciones (3 políticas x 3 cargas)
./run_all_experiments.sh 60  # 60 segundos cada experimento
```

### Análisis manual de resultados
```bash
# Analizar un experimento específico
python analysis/metrics.py --input results/RoundRobin_medium --output reports/

# Generar visualizaciones comparativas
python analysis/visualizations.py --results results --output reports
```

## 📊 Métricas Generadas

### Métricas del Sistema
- **Throughput**: Requests procesadas por segundo
- **Latencia**: Promedio, P50, P95, P99
- **Tasa de éxito/rechazo**: Porcentaje de requests exitosas

### Métricas por Servidor
- **Distribución de carga**: Requests por servidor
- **CPU**: Uso promedio y máximo
- **Tiempo de procesamiento**: Promedio por tipo de request
- **Rechazos**: Por CPU alta o cola llena

### Visualizaciones
- Comparación de throughput entre políticas
- Distribución de latencias
- Balance de carga entre servidores
- Tasas de rechazo
- Uso de CPU

## 🔧 Configuración

Editar `config.yaml` para ajustar:
- Tasa de llegada de requests
- Distribución de tipos de request
- Límites de CPU y cola
- Duración de simulación

## 📝 Logs

Los logs se guardan en formato JSON one-line en:
- `logs/client_input/`: Requests enviadas
- `logs/client_output/`: Respuestas recibidas
- `logs/server_input/`: Requests recibidas por servidores
- `logs/server_output/`: Requests completadas

Formato de log:
```json
{
  "request_id": "uuid",
  "server_id": 1,
  "request_type": "cpu_intensive",
  "timestamp": "2025-09-28T10:00:00Z",
  "event": "received",
  "cpu_usage": 75.3,
  "queue_length": 5
}
```

## 🐳 Docker

### Límites de recursos por contenedor
- **Servidores**: 1 CPU, 1GB RAM
- **Balanceador**: Sin límites específicos
- **Cliente**: Sin límites específicos

### Comandos útiles
```bash
# Ver logs en tiempo real
docker-compose logs -f

# Estado de contenedores
docker-compose ps

# Detener todo
docker-compose down

# Limpiar todo (incluyendo volúmenes)
docker-compose down -v
```

## 📈 Resultados Esperados

### Carga Baja
- Alta tasa de éxito (>95%)
- Baja latencia (<1s)
- CPU < 50%

### Carga Media
- Tasa de éxito moderada (80-95%)
- Latencia media (1-3s)
- CPU 50-75%

### Carga Alta
- Posibles rechazos por CPU
- Latencia variable (>3s)
- CPU cerca del límite (85%)

## 🤝 Autores

- Implementación del sistema distribuido
- Basado en los requisitos de MC714 - Sistemas Distribuidos
- UNICAMP - 2º Semestre 2025