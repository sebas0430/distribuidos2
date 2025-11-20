#!/bin/bash
# ==============================================================================
# SCRIPT DE MONITOREO EN TIEMPO REAL
# ==============================================================================

GREEN='\033[0;32m'
RED='\033[0;31m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

while true; do
    clear
    echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║     MONITOR DEL SISTEMA DISTRIBUIDO - BIBLIOTECA              ║${NC}"
    echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"
    echo ""
    
    # Función para verificar proceso
    check_process() {
        local name=$1
        local pattern=$2
        
        if pgrep -f "$pattern" > /dev/null; then
            COUNT=$(pgrep -f "$pattern" | wc -l)
            echo -e "${GREEN}✓${NC} $name (${COUNT} proceso(s))"
        else
            echo -e "${RED}✗${NC} $name"
        fi
    }
    
    echo -e "${YELLOW}SEDE 1:${NC}"
    echo "----------------------------------------"
    check_process "Gestor Almacenamiento " "gestor_almacenamiento.py.*Sede1"
    check_process "Actor Devolución      " "actores.py suscriptor Devolucion.*Sede1"
    check_process "Actor Renovación      " "actores.py suscriptor Renovacion.*Sede1"
    check_process "Actor Préstamo        " "actores.py prestamo.*Sede1"
    check_process "Gestor de Carga       " "gestor_carga.py.*Sede1"
    
    echo ""
    echo -e "${YELLOW}SEDE 2:${NC}"
    echo "----------------------------------------"
    check_process "Gestor Almacenamiento " "gestor_almacenamiento.py.*Sede2"
    check_process "Actor Devolución      " "actores.py suscriptor Devolucion.*Sede2"
    check_process "Actor Renovación      " "actores.py suscriptor Renovacion.*Sede2"
    check_process "Actor Préstamo        " "actores.py prestamo.*Sede2"
    check_process "Gestor de Carga       " "gestor_carga.py.*Sede2"
    
    echo ""
    echo -e "${YELLOW}CLIENTES:${NC}"
    echo "----------------------------------------"
    PS_COUNT=$(pgrep -f "proceso_solicitante.py" | wc -l)
    if [ $PS_COUNT -gt 0 ]; then
        echo -e "${GREEN}✓${NC} Procesos Solicitantes (${PS_COUNT} activos)"
    else
        echo -e "${RED}✗${NC} Procesos Solicitantes"
    fi
    
    echo ""
    echo -e "${YELLOW}ESTADÍSTICAS DE BASE DE DATOS:${NC}"
    echo "----------------------------------------"
    
    if [ -f "biblioteca_sede1.db" ]; then
        TOTAL_LIBROS=$(sqlite3 biblioteca_sede1.db "SELECT COUNT(*) FROM libros WHERE sede='Sede1';" 2>/dev/null)
        DISPONIBLES=$(sqlite3 biblioteca_sede1.db "SELECT SUM(ejemplares_disponibles) FROM libros WHERE sede='Sede1';" 2>/dev/null)
        PRESTAMOS=$(sqlite3 biblioteca_sede1.db "SELECT COUNT(*) FROM prestamos WHERE sede='Sede1';" 2>/dev/null)
        
        echo "Sede 1:"
        echo "  Libros: $TOTAL_LIBROS | Disponibles: $DISPONIBLES | Préstamos: $PRESTAMOS"
    fi
    
    if [ -f "biblioteca_sede2.db" ]; then
        TOTAL_LIBROS=$(sqlite3 biblioteca_sede2.db "SELECT COUNT(*) FROM libros WHERE sede='Sede2';" 2>/dev/null)
        DISPONIBLES=$(sqlite3 biblioteca_sede2.db "SELECT SUM(ejemplares_disponibles) FROM libros WHERE sede='Sede2';" 2>/dev/null)
        PRESTAMOS=$(sqlite3 biblioteca_sede2.db "SELECT COUNT(*) FROM prestamos WHERE sede='Sede2';" 2>/dev/null)
        
        echo "Sede 2:"
        echo "  Libros: $TOTAL_LIBROS | Disponibles: $DISPONIBLES | Préstamos: $PRESTAMOS"
    fi
    
    echo ""
    echo -e "${YELLOW}ÚLTIMAS OPERACIONES (logs):${NC}"
    echo "----------------------------------------"
    if [ -f "logs/gc_sede1.log" ]; then
        echo -e "${BLUE}Sede 1:${NC}"
        tail -n 3 logs/gc_sede1.log 2>/dev/null | sed 's/^/  /'
    fi
    
    if [ -f "logs/gc_sede2.log" ]; then
        echo -e "${BLUE}Sede 2:${NC}"
        tail -n 3 logs/gc_sede2.log 2>/dev/null | sed 's/^/  /'
    fi
    
    echo ""
    echo "Actualizando en 3 segundos... (Ctrl+C para salir)"
    
    sleep 3
done
