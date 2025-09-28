#!/bin/bash

# Variables de configuración con valores por defecto
POLICY=${1:-"RoundRobin"}     # Parámetro 1: Random, RoundRobin, LeastQueue
LOAD=${2:-"medium"}            # Parámetro 2: low, medium, high
DURATION=${3:-300}             # Parámetro 3: Duración en segundos

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}   SISTEMA DE BALANCEADOR DE CARGA    ${NC}"
echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}Configuración del experimento:${NC}"
echo -e "  - Política: ${YELLOW}$POLICY${NC}"
echo -e "  - Nivel de carga: ${YELLOW}$LOAD${NC}"
echo -e "  - Duración: ${YELLOW}$DURATION segundos${NC}"
echo -e "${BLUE}========================================${NC}\n"

# Verificar que los parámetros sean válidos
if [[ ! "$POLICY" =~ ^(Random|RoundRobin|LeastQueue)$ ]]; then
    echo -e "${RED}Error: Política inválida. Use: Random, RoundRobin o LeastQueue${NC}"
    exit 1
fi

if [[ ! "$LOAD" =~ ^(low|medium|high)$ ]]; then
    echo -e "${RED}Error: Nivel de carga inválido. Use: low, medium o high${NC}"
    exit 1
fi

# Crear directorios necesarios
echo -e "${GREEN}[1/8] Creando directorios de logs y resultados...${NC}"
mkdir -p logs/{client_input,client_output,server_input,server_output}
mkdir -p results/${POLICY}_${LOAD}
mkdir -p reports

# Actualizar configuración del balanceador
echo -e "${GREEN}[2/8] Actualizando configuración del balanceador para usar política: $POLICY${NC}"
sed -i "s/method: .*/method: \"$POLICY\"/" balancer/config.yaml

# Limpiar logs anteriores
echo -e "${GREEN}[3/8] Limpiando logs anteriores...${NC}"
rm -f logs/*/*

# Detener contenedores anteriores si existen
echo -e "${GREEN}[4/8] Deteniendo contenedores anteriores...${NC}"
docker compose down 2>/dev/null

# Construir imágenes si es necesario
echo -e "${GREEN}[5/8] Construyendo imágenes Docker...${NC}"
docker compose build

# Levantar el sistema (sin el cliente)
echo -e "${GREEN}[6/8] Levantando sistema (balanceador y servidores)...${NC}"
docker compose up -d balancer server1 server2 server3

# Esperar a que los servicios estén listos
echo -e "${YELLOW}Esperando a que los servicios estén listos...${NC}"
sleep 10

# Verificar que los servicios estén corriendo
echo -e "${GREEN}Verificando estado de los servicios:${NC}"
docker compose ps

# Ejecutar el cliente
echo -e "${GREEN}[7/8] Ejecutando cliente con carga $LOAD durante $DURATION segundos...${NC}"
docker compose run --rm client python client/client.py --load $LOAD --duration $DURATION

# Esperar un poco para que se completen las últimas requests
echo -e "${YELLOW}Esperando finalización de requests...${NC}"
sleep 5

# Recolectar logs
echo -e "${GREEN}[8/8] Recolectando logs...${NC}"
cp -r logs/* results/${POLICY}_${LOAD}/

# Mostrar estadísticas básicas
echo -e "\n${BLUE}========================================${NC}"
echo -e "${BLUE}        ESTADÍSTICAS BÁSICAS           ${NC}"
echo -e "${BLUE}========================================${NC}"

# Contar requests por tipo de log
if [ -f "logs/client_input/client.jsonl" ]; then
    TOTAL_SENT=$(wc -l < logs/client_input/client.jsonl)
    echo -e "Requests enviadas: ${YELLOW}$TOTAL_SENT${NC}"
fi

if [ -f "logs/client_output/client.jsonl" ]; then
    TOTAL_RECEIVED=$(grep "response_received" logs/client_output/client.jsonl | wc -l)
    TOTAL_FAILED=$(grep "response_failed\|request_error" logs/client_output/client.jsonl | wc -l)
    echo -e "Respuestas exitosas: ${GREEN}$TOTAL_RECEIVED${NC}"
    echo -e "Respuestas fallidas: ${RED}$TOTAL_FAILED${NC}"
fi

# Contar distribución por servidor
echo -e "\n${BLUE}Distribución por servidor:${NC}"
for i in 1 2 3; do
    if [ -f "logs/server_input/server_$i.jsonl" ]; then
        COUNT=$(grep "\"event\": \"received\"" logs/server_input/server_$i.jsonl | wc -l)
        REJECTED=$(grep "\"event\": \"rejected\"" logs/server_input/server_$i.jsonl | wc -l)
        echo -e "  Server $i: ${GREEN}$COUNT recibidas${NC}, ${RED}$REJECTED rechazadas${NC}"
    fi
done

# Detener el sistema
echo -e "\n${YELLOW}Deteniendo el sistema...${NC}"
docker compose down

echo -e "\n${GREEN}========================================${NC}"
echo -e "${GREEN}     EXPERIMENTO COMPLETADO            ${NC}"
echo -e "${GREEN}========================================${NC}"
echo -e "Los resultados se guardaron en: ${YELLOW}results/${POLICY}_${LOAD}/${NC}"
echo -e "\nPara analizar los resultados ejecute:"
echo -e "  ${BLUE}python analysis/metrics.py --input results/${POLICY}_${LOAD} --output reports/${NC}"