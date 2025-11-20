"""
Script para inicializar la base de datos SQLite del sistema de préstamo de libros.
Crea las tablas necesarias y las llena con 1000 libros de prueba.
"""

import sqlite3
import random
from datetime import datetime, timedelta

def crear_base_datos(nombre_bd="biblioteca.db", es_replica=False):
    """
    Crea la base de datos con las tablas necesarias.
    
    Args:
        nombre_bd: Nombre del archivo de base de datos
        es_replica: Si es True, crea una réplica idéntica
    """
    conn = sqlite3.connect(nombre_bd)
    cursor = conn.cursor()
    
    # Tabla de libros
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS libros (
            codigo TEXT PRIMARY KEY,
            titulo TEXT NOT NULL,
            autor TEXT NOT NULL,
            ejemplares_total INTEGER NOT NULL,
            ejemplares_disponibles INTEGER NOT NULL,
            sede TEXT NOT NULL
        )
    """)
    
    # Tabla de préstamos activos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS prestamos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo_libro TEXT NOT NULL,
            usuario TEXT NOT NULL,
            fecha_prestamo TEXT NOT NULL,
            fecha_devolucion TEXT NOT NULL,
            renovaciones INTEGER DEFAULT 0,
            sede TEXT NOT NULL,
            FOREIGN KEY (codigo_libro) REFERENCES libros(codigo)
        )
    """)
    
    # Tabla de log de operaciones (para auditoría)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS log_operaciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo_operacion TEXT NOT NULL,
            codigo_libro TEXT NOT NULL,
            usuario TEXT NOT NULL,
            fecha TEXT NOT NULL,
            resultado TEXT NOT NULL,
            sede TEXT NOT NULL
        )
    """)
    
    conn.commit()
    return conn

def generar_libros_iniciales(conn, num_libros=1000):
    """
    Genera datos iniciales de libros para el sistema.
    
    Args:
        conn: Conexión a la base de datos
        num_libros: Cantidad de libros a generar (default: 1000)
    """
    cursor = conn.cursor()
    
    # Listas para generar títulos variados
    prefijos = ["El arte de", "Historia de", "Introducción a", "Fundamentos de", 
                "Manual de", "Teoría de", "Práctica de", "Guía de", "Elementos de"]
    temas = ["Programación", "Matemáticas", "Física", "Química", "Biología", 
             "Literatura", "Filosofía", "Historia", "Ingeniería", "Sistemas Distribuidos",
             "Redes", "Inteligencia Artificial", "Bases de Datos", "Algoritmos",
             "Arquitectura", "Computación", "Cálculo", "Álgebra", "Geometría",
             "Estadística", "Economía", "Administración", "Derecho", "Medicina",
             "Arte", "Música", "Diseño", "Comunicación", "Sociología", "Psicología"]
    
    autores = ["García López", "Martínez Pérez", "Rodríguez Sánchez", "Fernández Gómez",
               "López Hernández", "González Martín", "Díaz Ruiz", "Moreno Jiménez",
               "Álvarez Torres", "Romero Navarro", "Silva Santos", "Castro Ortiz",
               "Vargas Ramos", "Mendoza Cruz", "Reyes Flores", "Vega Mora",
               "Gutiérrez Ríos", "Ramírez Guerrero", "Torres Medina", "Soto Aguilar"]
    
    libros_generados = []
    
    for i in range(num_libros):
        codigo = f"ISBN-{str(i+1).zfill(6)}"
        titulo = f"{random.choice(prefijos)} {random.choice(temas)} Vol. {random.randint(1, 5)}"
        autor = f"{random.choice(autores)}, {random.choice(['A.', 'B.', 'C.', 'D.', 'E.'])}"
        
        # Distribución realista de ejemplares
        if random.random() < 0.3:  # 30% tienen un solo ejemplar
            ejemplares_total = 1
        elif random.random() < 0.7:  # 40% tienen 2-5 ejemplares
            ejemplares_total = random.randint(2, 5)
        else:  # 30% tienen 6-10 ejemplares
            ejemplares_total = random.randint(6, 10)
        
        # Asignar sede (mitad y mitad aproximadamente)
        sede = "Sede1" if i < num_libros // 2 else "Sede2"
        
        libros_generados.append((codigo, titulo, autor, ejemplares_total, ejemplares_total, sede))
    
    cursor.executemany("""
        INSERT INTO libros (codigo, titulo, autor, ejemplares_total, ejemplares_disponibles, sede)
        VALUES (?, ?, ?, ?, ?, ?)
    """, libros_generados)
    
    conn.commit()
    print(f"✓ {num_libros} libros generados exitosamente")
    return libros_generados

def generar_prestamos_iniciales(conn, libros_generados, num_prestamos_sede1=50, num_prestamos_sede2=150):
    """
    Genera préstamos iniciales según las especificaciones del proyecto.
    
    Args:
        conn: Conexión a la base de datos
        libros_generados: Lista de libros generados
        num_prestamos_sede1: Número de préstamos en Sede1 (default: 50)
        num_prestamos_sede2: Número de préstamos en Sede2 (default: 150)
    """
    cursor = conn.cursor()
    
    # Separar libros por sede
    libros_sede1 = [l for l in libros_generados if l[5] == "Sede1"]
    libros_sede2 = [l for l in libros_generados if l[5] == "Sede2"]
    
    usuarios = [f"usuario{i:04d}" for i in range(1, 301)]
    
    def crear_prestamos(libros_sede, num_prestamos, sede):
        prestamos = []
        libros_con_ejemplares = [l for l in libros_sede if l[3] > 0]
        
        for _ in range(num_prestamos):
            if not libros_con_ejemplares:
                break
                
            libro = random.choice(libros_con_ejemplares)
            codigo = libro[0]
            usuario = random.choice(usuarios)
            
            # Fechas aleatorias en el pasado (últimos 14 días)
            dias_atras = random.randint(1, 14)
            fecha_prestamo = datetime.now() - timedelta(days=dias_atras)
            fecha_devolucion = fecha_prestamo + timedelta(days=14)
            
            renovaciones = random.randint(0, 2)
            
            prestamos.append((
                codigo,
                usuario,
                fecha_prestamo.strftime("%Y-%m-%d %H:%M:%S"),
                fecha_devolucion.strftime("%Y-%m-%d %H:%M:%S"),
                renovaciones,
                sede
            ))
            
            # Actualizar disponibilidad del libro
            cursor.execute("""
                UPDATE libros 
                SET ejemplares_disponibles = ejemplares_disponibles - 1
                WHERE codigo = ? AND ejemplares_disponibles > 0
            """, (codigo,))
            
            # Actualizar la lista de libros con ejemplares
            cursor.execute("SELECT ejemplares_disponibles FROM libros WHERE codigo = ?", (codigo,))
            disp = cursor.fetchone()[0]
            if disp == 0:
                libros_con_ejemplares = [l for l in libros_con_ejemplares if l[0] != codigo]
        
        return prestamos
    
    # Crear préstamos para ambas sedes
    prestamos_s1 = crear_prestamos(libros_sede1, num_prestamos_sede1, "Sede1")
    prestamos_s2 = crear_prestamos(libros_sede2, num_prestamos_sede2, "Sede2")
    
    cursor.executemany("""
        INSERT INTO prestamos (codigo_libro, usuario, fecha_prestamo, fecha_devolucion, renovaciones, sede)
        VALUES (?, ?, ?, ?, ?, ?)
    """, prestamos_s1 + prestamos_s2)
    
    conn.commit()
    print(f"✓ {len(prestamos_s1)} préstamos generados en Sede1")
    print(f"✓ {len(prestamos_s2)} préstamos generados en Sede2")

def mostrar_estadisticas(conn):
    """Muestra estadísticas de la base de datos creada."""
    cursor = conn.cursor()
    
    print("\n" + "="*60)
    print("ESTADÍSTICAS DE LA BASE DE DATOS")
    print("="*60)
    
    # Total de libros
    cursor.execute("SELECT COUNT(*) FROM libros")
    total_libros = cursor.fetchone()[0]
    print(f"Total de libros: {total_libros}")
    
    # Libros por sede
    cursor.execute("SELECT sede, COUNT(*) FROM libros GROUP BY sede")
    for sede, count in cursor.fetchall():
        print(f"  - {sede}: {count} libros")
    
    # Total de ejemplares
    cursor.execute("SELECT SUM(ejemplares_total) FROM libros")
    total_ejemplares = cursor.fetchone()[0]
    print(f"\nTotal de ejemplares: {total_ejemplares}")
    
    # Ejemplares disponibles
    cursor.execute("SELECT SUM(ejemplares_disponibles) FROM libros")
    ejemplares_disp = cursor.fetchone()[0]
    print(f"Ejemplares disponibles: {ejemplares_disp}")
    print(f"Ejemplares prestados: {total_ejemplares - ejemplares_disp}")
    
    # Préstamos activos por sede
    cursor.execute("SELECT sede, COUNT(*) FROM prestamos GROUP BY sede")
    print("\nPréstamos activos:")
    for sede, count in cursor.fetchall():
        print(f"  - {sede}: {count} préstamos")
    
    print("="*60 + "\n")

if __name__ == "__main__":
    print("\n🔧 INICIALIZANDO BASE DE DATOS DEL SISTEMA DE BIBLIOTECA")
    print("="*60)
    
    # Crear base de datos principal
    print("\n📚 Creando base de datos principal (biblioteca.db)...")
    conn_principal = crear_base_datos("biblioteca.db")
    libros = generar_libros_iniciales(conn_principal, 1000)
    generar_prestamos_iniciales(conn_principal, libros, 50, 150)
    mostrar_estadisticas(conn_principal)
    conn_principal.close()
    print("✓ Base de datos principal creada exitosamente")
    
    # Crear réplica (copia idéntica)
    print("\n📚 Creando réplica de base de datos (biblioteca_replica.db)...")
    conn_replica = crear_base_datos("biblioteca_replica.db", es_replica=True)
    generar_libros_iniciales(conn_replica, 1000)
    generar_prestamos_iniciales(conn_replica, libros, 50, 150)
    conn_replica.close()
    print("✓ Réplica creada exitosamente")
    
    print("\n✅ INICIALIZACIÓN COMPLETA")
    print("="*60)
    print("Archivos creados:")
    print("  - biblioteca.db (Base de datos principal)")
    print("  - biblioteca_replica.db (Réplica)")
    print("="*60 + "\n")