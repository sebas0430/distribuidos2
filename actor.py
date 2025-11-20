"""
Actores
Procesos que interactúan con el Gestor de Carga y el Gestor de Almacenamiento.
- Actores suscriptores para devoluciones y renovaciones (Pub/Sub asíncrono)
- Actor para préstamos (Request-Reply síncrono)
"""

import zmq
import json
import time
from datetime import datetime, timedelta

class ActorSuscriptor:
    """
    Actor que se suscribe a un tópico específico para procesar operaciones asíncronas.
    """
    
    def __init__(self, topico, puerto_suscripcion, gestor_almacenamiento_url, sede):
        """
        Inicializa un Actor Suscriptor.
        
        Args:
            topico: Tópico al que se suscribe ('Devolucion' o 'Renovacion')
            puerto_suscripcion: Puerto del publicador (Gestor de Carga)
            gestor_almacenamiento_url: URL del Gestor de Almacenamiento
            sede: Identificador de la sede
        """
        self.topico = topico
        self.sede = sede
        
        # Context de ZeroMQ
        self.context = zmq.Context()
        
        # Socket SUB para suscribirse a mensajes
        self.socket_sub = self.context.socket(zmq.SUB)
        self.socket_sub.connect(f"tcp://localhost:{puerto_suscripcion}")
        self.socket_sub.setsockopt_string(zmq.SUBSCRIBE, topico)
        
        # Socket REQ para comunicarse con el Gestor de Almacenamiento
        self.socket_ga = self.context.socket(zmq.REQ)
        self.socket_ga.connect(gestor_almacenamiento_url)
        
        self.activo = True
        
        print(f"✓ Actor Suscriptor iniciado")
        print(f"  - Tópico: {topico}")
        print(f"  - Sede: {sede}")
        print(f"  - Gestor de Almacenamiento: {gestor_almacenamiento_url}")
    
    def procesar_devolucion(self, datos):
        """
        Procesa una operación de devolución.
        
        Args:
            datos: Diccionario con información de la devolución
        """
        print(f"📥 [{self.topico}] Procesando devolución: Libro {datos['codigo_libro']}, Usuario {datos['usuario']}")
        
        # Enviar solicitud al Gestor de Almacenamiento
        solicitud = {
            'tipo': 'registrar_devolucion',
            'codigo_libro': datos['codigo_libro'],
            'usuario': datos['usuario']
        }
        
        self.socket_ga.send_json(solicitud)
        respuesta = self.socket_ga.recv_json()
        
        if respuesta.get('exito'):
            print(f"  ✓ Devolución procesada exitosamente")
        else:
            print(f"  ❌ Error procesando devolución: {respuesta.get('mensaje')}")
    
    def procesar_renovacion(self, datos):
        """
        Procesa una operación de renovación.
        
        Args:
            datos: Diccionario con información de la renovación
        """
        print(f"📥 [{self.topico}] Procesando renovación: Libro {datos['codigo_libro']}, Usuario {datos['usuario']}")
        
        # Enviar solicitud al Gestor de Almacenamiento
        solicitud = {
            'tipo': 'registrar_renovacion',
            'codigo_libro': datos['codigo_libro'],
            'usuario': datos['usuario'],
            'nueva_fecha': datos['nueva_fecha']
        }
        
        self.socket_ga.send_json(solicitud)
        respuesta = self.socket_ga.recv_json()
        
        if respuesta.get('exito'):
            print(f"  ✓ Renovación procesada: Nueva fecha {datos['nueva_fecha']}")
        else:
            print(f"  ❌ Error procesando renovación: {respuesta.get('mensaje')}")
    
    def ejecutar(self):
        """
        Bucle principal que escucha mensajes del tópico.
        """
        print(f"\n🚀 Actor Suscriptor escuchando tópico '{self.topico}'...\n")
        
        try:
            while self.activo:
                # Recibir mensaje del tópico
                mensaje = self.socket_sub.recv_string()
                
                # Separar tópico y datos (formato: "TOPICO {json}")
                partes = mensaje.split(' ', 1)
                if len(partes) == 2:
                    topico, datos_json = partes
                    datos = json.loads(datos_json)
                    
                    # Procesar según el tópico
                    if topico == 'Devolucion':
                        self.procesar_devolucion(datos)
                    elif topico == 'Renovacion':
                        self.procesar_renovacion(datos)
                
        except KeyboardInterrupt:
            print(f"\n\n🛑 Deteniendo Actor Suscriptor '{self.topico}'...")
        finally:
            self.detener()
    
    def detener(self):
        """Detiene el actor y cierra conexiones."""
        self.activo = False
        self.socket_sub.close()
        self.socket_ga.close()
        self.context.term()
        print(f"✓ Actor Suscriptor '{self.topico}' detenido")


class ActorPrestamo:
    """
    Actor que maneja solicitudes síncronas de préstamos.
    """
    
    def __init__(self, puerto_solicitudes, gestor_almacenamiento_url, sede):
        """
        Inicializa el Actor de Préstamos.
        
        Args:
            puerto_solicitudes: Puerto para recibir solicitudes del Gestor de Carga
            gestor_almacenamiento_url: URL del Gestor de Almacenamiento
            sede: Identificador de la sede
        """
        self.puerto_solicitudes = puerto_solicitudes
        self.sede = sede
        
        # Context de ZeroMQ
        self.context = zmq.Context()
        
        # Socket REP para recibir solicitudes síncronas
        self.socket_solicitudes = self.context.socket(zmq.REP)
        self.socket_solicitudes.bind(f"tcp://*:{puerto_solicitudes}")
        
        # Socket REQ para comunicarse con el Gestor de Almacenamiento
        self.socket_ga = self.context.socket(zmq.REQ)
        self.socket_ga.connect(gestor_almacenamiento_url)
        
        self.activo = True
        
        print(f"✓ Actor Préstamo iniciado")
        print(f"  - Puerto solicitudes: {puerto_solicitudes}")
        print(f"  - Sede: {sede}")
        print(f"  - Gestor de Almacenamiento: {gestor_almacenamiento_url}")
    
    def procesar_solicitud_prestamo(self, datos):
        """
        Procesa una solicitud de préstamo de forma síncrona.
        
        Args:
            datos: Diccionario con información de la solicitud
            
        Returns:
            dict: Resultado de la operación
        """
        codigo_libro = datos['codigo_libro']
        usuario = datos['usuario']
        
        print(f"📥 [PRESTAMO] Procesando solicitud: Libro {codigo_libro}, Usuario {usuario}")
        
        # Paso 1: Verificar disponibilidad
        self.socket_ga.send_json({
            'tipo': 'verificar_disponibilidad',
            'codigo_libro': codigo_libro
        })
        
        info_libro = self.socket_ga.recv_json()
        
        # Si no existe o no hay disponibles
        if not info_libro.get('existe'):
            print(f"  ❌ Libro no encontrado")
            return {
                'exito': False,
                'mensaje': 'El libro no existe en esta sede'
            }
        
        if not info_libro.get('disponible'):
            print(f"  ❌ Sin ejemplares disponibles")
            return {
                'exito': False,
                'mensaje': 'No hay ejemplares disponibles actualmente'
            }
        
        # Paso 2: Registrar el préstamo
        self.socket_ga.send_json({
            'tipo': 'registrar_prestamo',
            'codigo_libro': codigo_libro,
            'usuario': usuario
        })
        
        resultado = self.socket_ga.recv_json()
        
        if resultado.get('exito'):
            print(f"  ✓ Préstamo otorgado hasta {resultado['fecha_devolucion']}")
            return {
                'exito': True,
                'mensaje': f"Préstamo otorgado por 2 semanas",
                'fecha_devolucion': resultado['fecha_devolucion'],
                'titulo': info_libro.get('titulo'),
                'autor': info_libro.get('autor')
            }
        else:
            print(f"  ❌ Error registrando préstamo")
            return resultado
    
    def ejecutar(self):
        """
        Bucle principal que escucha solicitudes de préstamo.
        """
        print(f"\n🚀 Actor Préstamo esperando solicitudes...\n")
        
        try:
            while self.activo:
                # Recibir solicitud
                mensaje = self.socket_solicitudes.recv_json()
                
                # Procesar solicitud
                resultado = self.procesar_solicitud_prestamo(mensaje)
                
                # Enviar respuesta
                self.socket_solicitudes.send_json(resultado)
                
        except KeyboardInterrupt:
            print("\n\n🛑 Deteniendo Actor Préstamo...")
        finally:
            self.detener()
    
    def detener(self):
        """Detiene el actor y cierra conexiones."""
        self.activo = False
        self.socket_solicitudes.close()
        self.socket_ga.close()
        self.context.term()
        print("✓ Actor Préstamo detenido")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 3:
        print("Uso:")
        print("  Actor Suscriptor: python actores.py suscriptor <topico> <puerto_pub> <url_ga> <sede>")
        print("  Actor Préstamo: python actores.py prestamo <puerto_solicitudes> <url_ga> <sede>")
        print("\nEjemplos:")
        print("  python actores.py suscriptor Devolucion 5556 tcp://localhost:5555 Sede1")
        print("  python actores.py prestamo 5558 tcp://localhost:5555 Sede1")
        sys.exit(1)
    
    tipo_actor = sys.argv[1]
    
    if tipo_actor == "suscriptor":
        if len(sys.argv) < 6:
            print("Error: Argumentos insuficientes para Actor Suscriptor")
            sys.exit(1)
        
        topico = sys.argv[2]
        puerto_pub = sys.argv[3]
        url_ga = sys.argv[4]
        sede = sys.argv[5]
        
        actor = ActorSuscriptor(topico, puerto_pub, url_ga, sede)
        actor.ejecutar()
        
    elif tipo_actor == "prestamo":
        if len(sys.argv) < 5:
            print("Error: Argumentos insuficientes para Actor Préstamo")
            sys.exit(1)
        
        puerto_solicitudes = sys.argv[2]
        url_ga = sys.argv[3]
        sede = sys.argv[4]
        
        actor = ActorPrestamo(puerto_solicitudes, url_ga, sede)
        actor.ejecutar()
        
    else:
        print(f"Error: Tipo de actor '{tipo_actor}' no reconocido")
        print("Tipos válidos: suscriptor, prestamo")
        sys.exit(1)