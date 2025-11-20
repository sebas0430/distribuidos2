#!/bin/bash
# ==============================================================================
# SCRIPT PARA DETENER TODOS LOS PROCESOS DEL SISTEMA LOCAL
# ==============================================================================

echo "🛑 Deteniendo Sistema Distribuido Local..."
echo "========================================================================"

# Colores
RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

# Matar procesos por patrón
echo ""
echo "Deteniendo procesos..."

pkill -f "gestor_almacenamiento.py" && print_success "Gestores de Almacenamiento detenidos"
pkill -f "actores.py" && print_success "Actores detenidos"
pkill -f "gestor_carga.py" && print_success "Gestores de Carga detenidos"
pkill -f "proceso_solicitante.py" && print_success "Procesos Solicitantes detenidos"

sleep 2

# Verificar que no queden procesos
REMAINING=$(pgrep -f "gestor_almacenamiento.py|actores.py|gestor_carga.py|proceso_solicitante.py" | wc -l)

if [ $REMAINING -eq 0 ]; then
    echo ""
    print_success "Todos los procesos detenidos exitosamente"
else
    echo -e "${RED}⚠ Aún quedan $REMAINING procesos corriendo${NC}"
    echo "Ejecuta: ps aux | grep python3"
fi

echo ""
echo "========================================================================"
echo "✓ Sistema detenido"
echo "========================================================================"
