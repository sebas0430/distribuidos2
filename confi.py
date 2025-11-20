"""
Configuración centralizada del sistema distribuido.
Define IPs, puertos y configuraciones para todas las máquinas.
"""

# =============================================
# CONFIGURACIÓN DE MÁQUINAS
# =============================================

# IPs de las máquinas
MAQUINA_1_IP = "10.43.103.177"  # Gestor de Carga + Actores Sede1
MAQUINA_2_IP = "10.43.103.132"  # Gestor de Carga + Actores Sede2
MAQUINA_3_IP = "10.43.103.215"  # Procesos Solicitantes

# =============================================
# CONFIGURACIÓN DE PUERTOS - SEDE 1
# =============================================

SEDE1 = {
    'nombre': 'Sede1',
    'maquina_ip': MAQUINA_1_IP,
    
    # Gestor de Carga
    'gc_puerto_solicitudes': 5550,  # Puerto para recibir solicitudes de PS
    'gc_puerto_publicador': 5556,   # Puerto para publicar tópicos
    
    # Gestor de Almacenamiento
    'ga_puerto': 5555,              # Puerto para solicitudes de Actores
    'ga_bd_principal': 'biblioteca_sede1.db',
    'ga_bd_replica': 'biblioteca_sede1_replica.db',
    
    # Actores
    'actor_prestamo_puerto': 5558,  # Puerto para solicitudes síncronas de préstamo
    'actor_devolucion_topico': 'Devolucion',
    'actor_renovacion_topico': 'Renovacion',
}

# =============================================
# CONFIGURACIÓN DE PUERTOS - SEDE 2
# =============================================

SEDE2 = {
    'nombre': 'Sede2',
    'maquina_ip': MAQUINA_2_IP,
    
    # Gestor de Carga
    'gc_puerto_solicitudes': 5551,  # Puerto para recibir solicitudes de PS
    'gc_puerto_publicador': 5557,   # Puerto para publicar tópicos
    
    # Gestor de Almacenamiento
    'ga_puerto': 5560,              # Puerto para solicitudes de Actores
    'ga_bd_principal': 'biblioteca_sede2.db',
    'ga_bd_replica': 'biblioteca_sede2_replica.db',
    
    # Actores
    'actor_prestamo_puerto': 5561,  # Puerto para solicitudes síncronas de préstamo
    'actor_devolucion_topico': 'Devolucion',
    'actor_renovacion_topico': 'Renovacion',
}

# =============================================
# FUNCIONES DE UTILIDAD
# =============================================

def obtener_url_gestor_carga(sede):
    """Retorna la URL del Gestor de Carga de una sede."""
    config = SEDE1 if sede == 'Sede1' else SEDE2
    return f"tcp://{config['maquina_ip']}:{config['gc_puerto_solicitudes']}"

def obtener_url_gestor_almacenamiento(sede):
    """Retorna la URL del Gestor de Almacenamiento de una sede."""
    config = SEDE1 if sede == 'Sede1' else SEDE2
    return f"tcp://localhost:{config['ga_puerto']}"

def obtener_url_actor_prestamo(sede):
    """Retorna la URL del Actor de Préstamos de una sede."""
    config = SEDE1 if sede == 'Sede1' else SEDE2
    return f"tcp://localhost:{config['actor_prestamo_puerto']}"

def mostrar_configuracion():
    """Muestra la configuración completa del sistema."""
    print("\n" + "="*70)
    print("CONFIGURACIÓN DEL SISTEMA DISTRIBUIDO DE PRÉSTAMO DE LIBROS")
    print("="*70)
    
    for sede_config in [SEDE1, SEDE2]:
        print(f"\n{sede_config['nombre']}:")
        print(f"  Máquina: {sede_config['maquina_ip']}")
        print(f"  Gestor de Carga:")
        print(f"    - Puerto solicitudes PS: {sede_config['gc_puerto_solicitudes']}")
        print(f"    - Puerto publicador: {sede_config['gc_puerto_publicador']}")
        print(f"  Gestor de Almacenamiento:")
        print(f"    - Puerto: {sede_config['ga_puerto']}")
        print(f"    - BD Principal: {sede_config['ga_bd_principal']}")
        print(f"    - BD Réplica: {sede_config['ga_bd_replica']}")
        print(f"  Actor Préstamo:")
        print(f"    - Puerto: {sede_config['actor_prestamo_puerto']}")
    
    print(f"\nMáquina 3 (Procesos Solicitantes): {MAQUINA_3_IP}")
    print("="*70 + "\n")

if __name__ == "__main__":
    mostrar_configuracion()