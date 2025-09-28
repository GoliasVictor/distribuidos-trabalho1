#!/bin/bash

# Script de prueba rápida del sistema

# Colores
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}=== PRUEBA RÁPIDA DEL SISTEMA ===${NC}\n"

# 1. Limpiar y preparar
echo -e "${YELLOW}1. Limpiando contenedores anteriores...${NC}"
docker compose down
rm -rf logs/*
mkdir -p logs/{client_input,client_output,server_input,server_output}

# 2. Construir imágenes
echo -e "\n${YELLOW}2. Construyendo imágenes...${NC}"
docker compose build balancer server1 server2 server3 client

# 3. Levantar servicios
echo -e "\n${YELLOW}3. Levantando servicios...${NC}"
docker compose up -d balancer server1 server2 server3

# 4. Esperar a que estén listos
echo -e "\n${YELLOW}4. Esperando 10 segundos...${NC}"
sleep 10

# 5. Verificar servicios
echo -e "\n${YELLOW}5. Estado de los servicios:${NC}"
docker compose ps

# 6. Probar conectividad al balanceador
echo -e "\n${YELLOW}6. Probando conectividad al balanceador...${NC}"
curl -X POST http://localhost:8080 -H "Content-Type: application/json" \
  -d '{"request_id":"test","message":"test","request_type":"cpu_intensive"}' \
  -m 5 || echo -e "${RED}Error: No se pudo conectar al balanceador${NC}"

# 7. Ejecutar cliente de prueba (5 segundos)
echo -e "\n${YELLOW}7. Ejecutando cliente de prueba (5 segundos)...${NC}"
docker compose run --rm client python client/client.py --load low --duration 5

# 8. Verificar logs
echo -e "\n${YELLOW}8. Verificando logs generados...${NC}"
echo "Client input logs: $(wc -l logs/client_input/client.jsonl 2>/dev/null || echo "0")"
echo "Client output logs: $(wc -l logs/client_output/client.jsonl 2>/dev/null || echo "0")"

# 9. Limpiar
echo -e "\n${YELLOW}9. Deteniendo servicios...${NC}"
docker compose down

echo -e "\n${GREEN}=== PRUEBA COMPLETADA ===${NC}"