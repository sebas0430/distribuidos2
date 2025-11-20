"""
Gestor de Carga (GC)
Recibe peticiones de los Procesos Solicitantes y las procesa según el tipo:
- Devolución y Renovación: responde inmediatamente y publica al tópico correspondiente (asíncrono)
- Préstamo: envía solicitud al Actor de Préstamos y espera respuesta (síncrono)
"""

import zmq
import json
import time
from datetime import datetime, timedelta

class GestorCarga:
    """
    Gestor de Carga que maneja las solicitudes de los Procesos Solicitantes.
    """
    
    def __init__(self, puerto_solicitudes, puerto_publicador, actor_prestamo_url, sede):
        """
        Inicializa el Gestor de Carga.
        
        Args:
            puerto_solicitudes: Puerto para recibir solicitudes de PS
            puerto_publicador: Puerto para publicar tópicos (devolución/renovación)
            actor_prestamo_url: URL del Actor de Préstamos
            sede: Identificador de la sede (Sede1 o Sede2)
        """
        self.puerto_solicitudes = puerto_solicitudes
        self.puerto_publicador = puerto_publicador
        self.sede = sede
        
        # Context de ZeroMQ
        self.context = zmq.Context()
        
        # Socket REP para recibir solicitudes de los PS
        self.socket_solicitudes = self.context.socket(zmq.REP)
        self.socket_solicitudes.bind(f"tcp://*:{puerto_solicitudes}")
        
        # Socket PUB para publicar tópicos
        self.socket_publicador = self.context.socket(zmq.PUB)
        self.socket_publicador.bind(f"tcp://*:{puerto_publicador}")
        
        # Socket REQ para comunicarse con el Actor de Préstamos
        self.socket_prestamo = self.context.socket(zmq.REQ)
        self.socket_prestamo.connect(actor_prestamo_url)
        
        # Dar tiempo para que los suscriptores se conecten
        time.sleep(0.5)
        
        self.activo = True
        
        # Estadísticas
        self.stats = {
            'devoluciones': 0,
            'renovaciones': 0,
            'prestamos_aprobados': 0,
            'prestamos_rechazados': 0
        }
        
        print(f"✓ Gestor de Carga iniciado en {sede}")
        print(f"  - Puerto solicitudes: {puerto_solicitudes}")
        print(f"  - Puerto publicador: {puerto_publicador}")
        print(f"  - Actor Préstamos: {actor_prestamo_url}")
    
    def procesar_devolucion(self, datos):
        """
        Procesa una solicitud de devolución (asíncrona).
        Responde inmediatamente al PS y publica al tópico.
        
        Args:
            datos: Diccionario con información de la devolución
            
        Returns:
            dict: Respuesta para el PS
        """
        codigo_libro = datos['codigo_libro']
        usuario = datos['usuario']
        
        print(f"📥 [DEVOLUCION] Recibida: Libro {codigo_libro}, Usuario {usuario}")
        
        # Responder inmediatamente al PS
        respuesta = {
            'exito': True,
            'mensaje': 'La biblioteca está recibiendo el libro. Gracias por devolverlo.',
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # Publicar al tópico Devolucion para que los Actores lo procesen
        mensaje_topico = {
            'codigo_libro': codigo_libro,
            'usuario': usuario,
            'sede': self.sede,
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        self.socket_publicador.send_string(f"Devolucion {json.dumps(mensaje_topico)}")
        
        self.stats['devoluciones'] += 1
        print(f"  ✓ Devolución aceptada y publicada al tópico")
        
        return respuesta
    
    def procesar_renovacion(self, datos):
        """
        Procesa una solicitud de renovación (asíncrona).
        Responde inmediatamente al PS con la nueva fecha y publica al tópico.
        
        Args:
            datos: Diccionario con información de la renovación
            
        Returns:
            dict: Respuesta para el PS
        """
        codigo_libro = datos['codigo_libro']
        usuario = datos['usuario']
        
        print(f"📥 [RENOVACION] Recibida: Libro {codigo_libro}, Usuario {usuario}")
        
        # Calcular nueva fecha de entrega (1 semana adicional)
        fecha_actual = datetime.now()
        nueva_fecha = fecha_actual + timedelta(days=7)
        
        # Responder inmediatamente al PS
        respuesta = {
            'exito': True,
            'mensaje': 'Renovación aceptada',
            'nueva_fecha_devolucion': nueva_fecha.strftime("%Y-%m-%d %H:%M:%S"),
            'fecha_actual': fecha_actual.strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # Publicar al tópico Renovacion
        mensaje_topico = {
            'codigo_libro': codigo_libro,
            'usuario': usuario,
            'fecha_actual': fecha_actual.strftime("%Y-%m-%d %H:%M:%S"),
            'nueva_fecha': nueva_fecha.strftime("%Y-%m-%d %H:%M:%S"),
            'sede': self.sede
        }
        
        self.socket_publicador.send_string(f"Renovacion {json.dumps(mensaje_topico)}")
        
        self.stats['renovaciones'] += 1
        print(f"  ✓ Renovación aceptada. Nueva fecha: {nueva_fecha.strftime('%Y-%m-%d')}")
        
        return respuesta
    
    def procesar_prestamo(self, datos):
        """
        Procesa una solicitud de préstamo (síncrona).
        Espera respuesta del Actor de Préstamos antes de responder al PS.
        
        Args:
            datos: Diccionario con información de la solicitud
            
        Returns:
            dict: Respuesta para el PS
        """
        codigo_libro = datos['codigo_libro']
        usuario = datos['usuario']
        
        print(f"📥 [PRESTAMO] Recibida: Libro {codigo_libro}, Usuario {usuario}")
        
        # Enviar solicitud al Actor de Préstamos (comunicación síncrona)
        solicitud = {
            'codigo_libro': codigo_libro,
            'usuario': usuario,
            'sede': self.sede
        }
        
        tiempo_inicio = time.time()
        self.socket_prestamo.send_json(solicitud)
        respuesta = self.socket_prestamo.recv_json()
        tiempo_respuesta = time.time() - tiempo_inicio
        
        # Agregar información de timing
        respuesta['tiempo_respuesta'] = tiempo_respuesta
        
        if respuesta.get('exito'):
            self.stats['prestamos_aprobados'] += 1
            print(f"  ✓ Préstamo aprobado en {tiempo_respuesta:.3f}s")
        else:
            self.stats['prestamos_rechazados'] += 1
            print(f"  ❌ Préstamo rechazado: {respuesta.get('mensaje')}")
        
        return respuesta
    
    def mostrar_estadisticas(self):
        """Muestra estadísticas del gestor."""
        print("\n" + "="*50)
        print(f"ESTADÍSTICAS DEL GESTOR DE CARGA - {self.sede}")
        print("="*50)
        print(f"Devoluciones procesadas: {self.stats['devoluciones']}")
        print(f"Renovaciones procesadas: {self.stats['renovaciones']}")
        print(f"Préstamos aprobados: {self.stats['prestamos_aprobados']}")
        print(f"Préstamos rechazados: {self.stats['prestamos_rechazados']}")
        print(f"Total operaciones: {sum(self.stats.values())}")
        print("="*50 + "\n")
    
    def ejecutar(self):
        """
        Bucle principal que escucha solicitudes de los PS.
        """
        print(f"\n🚀 Gestor de Carga {self.sede} esperando solicitudes...\n")
        
        try:
            contador = 0
            while self.activo:
                # Recibir solicitud del PS
                mensaje = self.socket_solicitudes.recv_json()
                
                tipo_operacion = mensaje.get('tipo')
                
                # Procesar según tipo de operación
                if tipo_operacion == 'devolver':
                    respuesta = self.procesar_devolucion(mensaje)
                    
                elif tipo_operacion == 'renovar':
                    respuesta = self.procesar_renovacion(mensaje)
                    
                elif tipo_operacion == 'prestar':
                    respuesta = self.procesar_prestamo(mensaje)
                    
                else:
                    respuesta = {
                        'exito': False,
                        'mensaje': f"Tipo de operación '{tipo_operacion}' no reconocido"
                    }
                
                # Enviar respuesta al PS
                self.socket_solicitudes.send_json(respuesta)
                
                contador += 1
                
                # Mostrar estadísticas cada 50 operaciones
                if contador % 50 == 0:
                    self.mostrar_estadisticas()
                
        except KeyboardInterrupt:
            print("\n\n🛑 Deteniendo Gestor de Carga...")
            self.mostrar_estadisticas()
        finally:
            self.detener()
    
    def detener(self):
        """Detiene el gestor y cierra conexiones."""
        self.activo = False
        self.socket_solicitudes.close()
        self.socket_publicador.close()
        self.socket_prestamo.close()
        self.context.term()
        print("✓ Gestor de Carga detenido")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 5:
        print("Uso: python gestor_carga.py <puerto_solicitudes> <puerto_publicador> <url_actor_prestamo> <sede>")
        print("Ejemplo: python gestor_carga.py 5550 5556 tcp://localhost:5558 Sede1")
        sys.exit(1)
    
    puerto_solicitudes = sys.argv[1]
    puerto_publicador = sys.argv[2]
    url_actor_prestamo = sys.argv[3]
    sede = sys.argv[4]
    
    gestor = GestorCarga(puerto_solicitudes, puerto_publicador, url_actor_prestamo, sede)
    gestor.ejecutar()