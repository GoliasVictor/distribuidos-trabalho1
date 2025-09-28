#!/bin/bash

# Script para ejecutar todos los experimentos automáticamente

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}   EJECUTANDO TODOS LOS EXPERIMENTOS   ${NC}"
echo -e "${BLUE}========================================${NC}"

# Duración por defecto
DURATION=${1:-60}  # 60 segundos por defecto, puede cambiarse con parámetro

echo -e "${GREEN}Duración de cada experimento: ${YELLOW}$DURATION segundos${NC}\n"

# Crear directorios necesarios
mkdir -p results reports logs/{client_input,client_output,server_input,server_output}

# Array de políticas y niveles de carga
policies=("Random" "RoundRobin" "LeastQueue")
loads=("low" "medium" "high")

total_experiments=$((${#policies[@]} * ${#loads[@]}))
current=0

# Ejecutar cada combinación
for policy in "${policies[@]}"; do
    for load in "${loads[@]}"; do
        current=$((current + 1))
        
        echo -e "\n${BLUE}========================================${NC}"
        echo -e "${GREEN}Experimento $current/$total_experiments${NC}"
        echo -e "${BLUE}========================================${NC}"
        
        # Ejecutar experimento
        ./run_experiment.sh "$policy" "$load" "$DURATION"
        
        # Analizar métricas inmediatamente
        echo -e "\n${YELLOW}Analizando métricas...${NC}"
        python analysis/metrics.py --input "results/${policy}_${load}" --output "results/${policy}_${load}"
        
        # Pausa entre experimentos
        if [ $current -lt $total_experiments ]; then
            echo -e "\n${YELLOW}Esperando 10 segundos antes del siguiente experimento...${NC}"
            sleep 10
        fi
    done
done

echo -e "\n${BLUE}========================================${NC}"
echo -e "${GREEN}   TODOS LOS EXPERIMENTOS COMPLETADOS  ${NC}"
echo -e "${BLUE}========================================${NC}"

# Generar visualizaciones comparativas
echo -e "\n${YELLOW}Generando visualizaciones comparativas...${NC}"
python analysis/visualizations.py --results results --output reports

echo -e "\n${GREEN}✅ Proceso completado!${NC}"
echo -e "Los resultados están en:"
echo -e "  - Logs y métricas: ${YELLOW}results/${NC}"
echo -e "  - Visualizaciones: ${YELLOW}reports/${NC}"
echo -e "\n${BLUE}Para ver el resumen de métricas:${NC}"
echo -e "  cat reports/metrics_summary.csv"