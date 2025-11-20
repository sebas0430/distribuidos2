"""
Script para generar archivos de requerimientos para los Procesos Solicitantes.
Crea archivos con diferentes distribuciones de operaciones.
"""

import random
import sys

def generar_archivo_requerimientos(nombre_archivo, num_requerimientos=20, sede="Sede1"):
    """
    Genera un archivo con requerimientos aleatorios.
    
    Args:
        nombre_archivo: Nombre del archivo a crear
        num_requerimientos: Cantidad de requerimientos a generar
        sede: Sede para la cual generar los códigos de libros
    """
    
    # Distribución de operaciones (ajustable)
    # 40% devoluciones, 30% renovaciones, 30% préstamos
    tipos_operacion = ['devolver'] * 40 + ['renovar'] * 30 + ['prestar'] * 30
    
    # Generar códigos de libro según la sede
    if sede == "Sede1":
        # Sede1 tiene libros del 1 al 500
        rango_inicio, rango_fin = 1, 500
    else:
        # Sede2 tiene libros del 501 al 1000
        rango_inicio, rango_fin = 501, 1000
    
    # Generar usuarios aleatorios
    usuarios = [f"usuario{i:04d}" for i in range(1, 301)]
    
    requerimientos = []
    
    for i in range(num_requerimientos):
        tipo = random.choice(tipos_operacion)
        codigo_libro = f"ISBN-{random.randint(rango_inicio, rango_fin):06d}"
        usuario = random.choice(usuarios)
        
        requerimientos.append(f"{tipo},{codigo_libro},{usuario}")
    
    # Escribir al archivo
    try:
        with open(nombre_archivo, 'w', encoding='utf-8') as f:
            # Escribir encabezado
            f.write("# Archivo de requerimientos para Proceso Solicitante\n")
            f.write("# Formato: TIPO_OPERACION,CODIGO_LIBRO,USUARIO\n")
            f.write(f"# Tipos válidos: devolver, renovar, prestar\n")
            f.write(f"# Generado para {sede}\n")
            f.write("#\n\n")
            
            # Escribir requerimientos
            for req in requerimientos:
                f.write(req + "\n")
        
        print(f"✓ Archivo '{nombre_archivo}' creado con {num_requerimientos} requerimientos para {sede}")
        
        # Mostrar estadísticas
        stats = {
            'devolver': sum(1 for r in requerimientos if r.startswith('devolver')),
            'renovar': sum(1 for r in requerimientos if r.startswith('renovar')),
            'prestar': sum(1 for r in requerimientos if r.startswith('prestar'))
        }
        
        print(f"  - Devoluciones: {stats['devolver']}")
        print(f"  - Renovaciones: {stats['renovar']}")
        print(f"  - Préstamos: {stats['prestar']}")
        
    except Exception as e:
        print(f"❌ Error creando archivo: {e}")

def generar_multiples_archivos():
    """
    Genera varios archivos de requerimientos para diferentes procesos y sedes.
    """
    print("\n🔧 GENERANDO ARCHIVOS DE REQUERIMIENTOS")
    print("="*60)
    
    # Configuración: (nombre_archivo, num_requerimientos, sede)
    archivos = [
        ("requerimientos_sede1_ps1.txt", 30, "Sede1"),
        ("requerimientos_sede1_ps2.txt", 30, "Sede1"),
        ("requerimientos_sede2_ps1.txt", 30, "Sede2"),
        ("requerimientos_sede2_ps2.txt", 30, "Sede2"),
    ]
    
    for nombre, num_req, sede in archivos:
        generar_archivo_requerimientos(nombre, num_req, sede)
        print()
    
    print("="*60)
    print("✅ Archivos de requerimientos generados exitosamente\n")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Modo individual: generar un archivo específico
        if len(sys.argv) < 4:
            print("Uso: python generar_requerimientos.py <nombre_archivo> <num_requerimientos> <sede>")
            print("Ejemplo: python generar_requerimientos.py requerimientos.txt 25 Sede1")
            print("\nO sin argumentos para generar archivos predeterminados")
            sys.exit(1)
        
        nombre_archivo = sys.argv[1]
        num_requerimientos = int(sys.argv[2])
        sede = sys.argv[3]
        
        generar_archivo_requerimientos(nombre_archivo, num_requerimientos, sede)
    else:
        # Modo batch: generar múltiples archivos
        generar_multiples_archivos()