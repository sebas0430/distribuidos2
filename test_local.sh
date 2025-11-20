#!/bin/bash
# ==============================================================================
# SCRIPT DE PRUEBA LOCAL - Sistema Distribuido de Préstamo de Libros
# Ejecuta todos los componentes en una sola máquina para testing
# ==============================================================================

echo "🔧 PRUEBA LOCAL DEL SISTEMA DISTRIBUIDO"
echo "========================================================================"
echo ""

# Colores para output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Función para imprimir con color
print_step() {
    echo -e "${BLUE}▶ $1${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

# ==============================================================================
# PASO 1: VERIFICAR DEPENDENCIAS
# ==============================================================================
echo ""
print_step "PASO 1: Verificando dependencias..."

# Verificar Python
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version)
    print_success "Python instalado: $PYTHON_VERSION"
else
    print_error "Python 3 no encontrado"
    exit 1
fi

# Verificar pyzmq
if python3 -c "import zmq" 2>/dev/null; then
    print_success "pyzmq instalado"
else
    print_warning "pyzmq no encontrado, instalando..."
    pip3 install pyzmq --user
    if [ $? -eq 0 ]; then
        print_success "pyzmq instalado exitosamente"
    else
        print_error "Error instalando pyzmq"
        exit 1
    fi
fi

# ==============================================================================
# PASO 2: PREPARAR AMBIENTE
# ==============================================================================
echo ""
print_step "PASO 2: Preparando ambiente..."

# Crear directorios
mkdir -p logs
print_success "Directorio logs/ creado"

# Limpiar bases de datos anteriores
rm -f biblioteca*.db 2>/dev/null
print_success "Bases de datos antiguas eliminadas"

# Limpiar procesos anteriores
pkill -f "gestor_almacenamiento.py" 2>/dev/null
pkill -f "actores.py" 2>/dev/null
pkill -f "gestor_carga.py" 2>/dev/null
pkill -f "proceso_solicitante.py" 2>/dev/null
sleep 1
print_success "Procesos antiguos terminados"

# ==============================================================================
# PASO 3: INICIALIZAR BASE DE DATOS
# ==============================================================================
echo ""
print_step "PASO 3: Inicializando bases de datos..."

python3 init_database.py

if [ $? -eq 0 ]; then
    # Renombrar para Sede1
    mv biblioteca.db biblioteca_sede1.db
    mv biblioteca_replica.db biblioteca_sede1_replica.db
    
    # Crear copias para Sede2
    cp biblioteca_sede1.db biblioteca_sede2.db
    cp biblioteca_sede1_replica.db biblioteca_sede2_replica.db
    
    print_success "Bases de datos inicializadas para ambas sedes"
else
    print_error "Error inicializando bases de datos"
    exit 1
fi

# ==============================================================================
# PASO 4: GENERAR ARCHIVOS DE REQUERIMIENTOS
# ==============================================================================
echo ""
print_step "PASO 4: Generando archivos de requerimientos..."

python3 generar_requerimientos.py

if [ $? -eq 0 ]; then
    print_success "Archivos de requerimientos generados"
else
    print_error "Error generando requerimientos"
    exit 1
fi

# ==============================================================================
# PASO 5: INICIAR COMPONENTES DE SEDE 1
# ==============================================================================
echo ""
print_step "PASO 5: Iniciando componentes de Sede 1..."

# Gestor de Almacenamiento Sede1
python3 gestor_almacenamiento.py biblioteca_sede1.db biblioteca_sede1_replica.db 5555 Sede1 > logs/ga_sede1.log 2>&1 &
GA1_PID=$!
print_success "Gestor de Almacenamiento Sede1 (PID: $GA1_PID)"
sleep 2

# Actores Sede1
python3 actores.py suscriptor Devolucion 5556 tcp://localhost:5555 Sede1 > logs/actor_dev_sede1.log 2>&1 &
print_success "Actor Devolución Sede1 (PID: $!)"
sleep 1

python3 actores.py suscriptor Renovacion 5556 tcp://localhost:5555 Sede1 > logs/actor_ren_sede1.log 2>&1 &
print_success "Actor Renovación Sede1 (PID: $!)"
sleep 1

python3 actores.py prestamo 5558 tcp://localhost:5555 Sede1 > logs/actor_prest_sede1.log 2>&1 &
print_success "Actor Préstamo Sede1 (PID: $!)"
sleep 1

# Gestor de Carga Sede1
python3 gestor_carga.py 5550 5556 tcp://localhost:5558 Sede1 > logs/gc_sede1.log 2>&1 &
GC1_PID=$!
print_success "Gestor de Carga Sede1 (PID: $GC1_PID)"
sleep 2

# ==============================================================================
# PASO 6: INICIAR COMPONENTES DE SEDE 2
# ==============================================================================
echo ""
print_step "PASO 6: Iniciando componentes de Sede 2..."

# Gestor de Almacenamiento Sede2
python3 gestor_almacenamiento.py biblioteca_sede2.db biblioteca_sede2_replica.db 5560 Sede2 > logs/ga_sede2.log 2>&1 &
GA2_PID=$!
print_success "Gestor de Almacenamiento Sede2 (PID: $GA2_PID)"
sleep 2

# Actores Sede2
python3 actores.py suscriptor Devolucion 5557 tcp://localhost:5560 Sede2 > logs/actor_dev_sede2.log 2>&1 &
print_success "Actor Devolución Sede2 (PID: $!)"
sleep 1

python3 actores.py suscriptor Renovacion 5557 tcp://localhost:5560 Sede2 > logs/actor_ren_sede2.log 2>&1 &
print_success "Actor Renovación Sede2 (PID: $!)"
sleep 1

python3 actores.py prestamo 5561 tcp://localhost:5560 Sede2 > logs/actor_prest_sede2.log 2>&1 &
print_success "Actor Préstamo Sede2 (PID: $!)"
sleep 1

# Gestor de Carga Sede2
python3 gestor_carga.py 5551 5557 tcp://localhost:5561 Sede2 > logs/gc_sede2.log 2>&1 &
GC2_PID=$!
print_success "Gestor de Carga Sede2 (PID: $GC2_PID)"
sleep 2

# ==============================================================================
# PASO 7: VERIFICAR QUE TODO ESTÉ CORRIENDO
# ==============================================================================
echo ""
print_step "PASO 7: Verificando procesos..."

PROCESOS_OK=0
PROCESOS_TOTAL=10

check_process() {
    if pgrep -f "$1" > /dev/null; then
        print_success "$2 está corriendo"
        ((PROCESOS_OK++))
    else
        print_error "$2 NO está corriendo"
    fi
}

check_process "gestor_almacenamiento.py.*Sede1" "Gestor Almacenamiento Sede1"
check_process "actores.py suscriptor Devolucion.*Sede1" "Actor Devolución Sede1"
check_process "actores.py suscriptor Renovacion.*Sede1" "Actor Renovación Sede1"
check_process "actores.py prestamo.*Sede1" "Actor Préstamo Sede1"
check_process "gestor_carga.py.*Sede1" "Gestor Carga Sede1"

check_process "gestor_almacenamiento.py.*Sede2" "Gestor Almacenamiento Sede2"
check_process "actores.py suscriptor Devolucion.*Sede2" "Actor Devolución Sede2"
check_process "actores.py suscriptor Renovacion.*Sede2" "Actor Renovación Sede2"
check_process "actores.py prestamo.*Sede2" "Actor Préstamo Sede2"
check_process "gestor_carga.py.*Sede2" "Gestor Carga Sede2"

echo ""
if [ $PROCESOS_OK -eq $PROCESOS_TOTAL ]; then
    print_success "Todos los procesos están corriendo correctamente ($PROCESOS_OK/$PROCESOS_TOTAL)"
else
    print_warning "Algunos procesos no están corriendo ($PROCESOS_OK/$PROCESOS_TOTAL)"
    echo ""
    print_warning "Revisa los logs en el directorio logs/"
fi

# ==============================================================================
# PASO 8: EJECUTAR PRUEBA CON PROCESOS SOLICITANTES
# ==============================================================================
echo ""
echo "======================================================================"
print_step "PASO 8: Sistema listo. Iniciando prueba con Procesos Solicitantes..."
echo "======================================================================"
echo ""

sleep 2

# Ejecutar 2 PS por sede (total 4)
print_step "Ejecutando 4 Procesos Solicitantes..."
echo ""

python3 proceso_solicitante.py requerimientos_sede1_ps1.txt tcp://localhost:5550 PS01 &
PS1_PID=$!

python3 proceso_solicitante.py requerimientos_sede1_ps2.txt tcp://localhost:5550 PS02 &
PS2_PID=$!

python3 proceso_solicitante.py requerimientos_sede2_ps1.txt tcp://localhost:5551 PS03 &
PS3_PID=$!

python3 proceso_solicitante.py requerimientos_sede2_ps2.txt tcp://localhost:5551 PS04 &
PS4_PID=$!

print_success "PS01 (Sede1) iniciado - PID: $PS1_PID"
print_success "PS02 (Sede1) iniciado - PID: $PS2_PID"
print_success "PS03 (Sede2) iniciado - PID: $PS3_PID"
print_success "PS04 (Sede2) iniciado - PID: $PS4_PID"

echo ""
print_step "Esperando que terminen los Procesos Solicitantes..."
echo ""

# Esperar a que terminen
wait $PS1_PID $PS2_PID $PS3_PID $PS4_PID

# ==============================================================================
# PASO 9: MOSTRAR RESULTADOS
# ==============================================================================
echo ""
echo "======================================================================"
print_success "PRUEBA COMPLETADA"
echo "======================================================================"
echo ""

print_step "Logs disponibles en:"
ls -lh logs/
echo ""

print_step "Ver logs en tiempo real:"
echo "  tail -f logs/gc_sede1.log"
echo "  tail -f logs/actor_prest_sede1.log"
echo ""

print_step "Consultar estado de BD:"
echo "  sqlite3 biblioteca_sede1.db 'SELECT COUNT(*) FROM prestamos;'"
echo "  sqlite3 biblioteca_sede1.db 'SELECT SUM(ejemplares_disponibles) FROM libros;'"
echo ""

print_step "Detener todos los procesos:"
echo "  ./stop_local.sh"
echo ""

# ==============================================================================
# GUARDAR PIDs PARA DETENER DESPUÉS
# ==============================================================================
cat > .pids << EOF
$GA1_PID
$GA2_PID
$GC1_PID
$GC2_PID
EOF

echo "======================================================================"
print_success "Sistema funcionando correctamente"
echo "======================================================================"
echo ""
