"""
Gestor de Almacenamiento (GA)
Maneja las operaciones sobre la réplica primaria de la BD y actualiza la réplica secundaria.
Las actualizaciones a la réplica secundaria se realizan de forma asíncrona.
"""

import zmq
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from queue import Queue

class GestorAlmacenamiento:
    """
    Gestor de Almacenamiento que maneja la persistencia de datos y réplicas.
    """
    
    def __init__(self, bd_principal, bd_replica, puerto_solicitudes, sede):
        """
        Inicializa el Gestor de Almacenamiento.
        
        Args:
            bd_principal: Ruta a la base de datos principal
            bd_replica: Ruta a la base de datos réplica
            puerto_solicitudes: Puerto para recibir solicitudes de los Actores
            sede: Identificador de la sede (Sede1 o Sede2)
        """
        self.bd_principal = bd_principal
        self.bd_replica = bd_replica
        self.puerto_solicitudes = puerto_solicitudes
        self.sede = sede
        
        # Cola para actualizaciones asíncronas de la réplica
        self.cola_replica = Queue()
        
        # Context de ZeroMQ
        self.context = zmq.Context()
        
        # Socket REP para recibir solicitudes de los Actores
        self.socket_solicitudes = self.context.socket(zmq.REP)
        self.socket_solicitudes.bind(f"tcp://*:{puerto_solicitudes}")
        
        # Iniciar hilo para replicación asíncrona
        self.hilo_replicacion = threading.Thread(target=self._procesar_replicacion, daemon=True)
        self.hilo_replicacion.start()
        
        # Bandera para controlar ejecución
        self.activo = True
        
        print(f"✓ Gestor de Almacenamiento iniciado en {sede}")
        print(f"  - BD Principal: {bd_principal}")
        print(f"  - BD Réplica: {bd_replica}")
        print(f"  - Puerto solicitudes: {puerto_solicitudes}")
    
    def _conectar_bd(self, bd_path):
        """Crea una conexión a la base de datos."""
        conn = sqlite3.connect(bd_path)
        conn.row_factory = sqlite3.Row  # Para acceder a columnas por nombre
        return conn
    
    def _procesar_replicacion(self):
        """
        Hilo que procesa la cola de actualizaciones para la réplica.
        Las actualizaciones se realizan de forma asíncrona.
        """
        while self.activo:
            try:
                # Esperar operación de la cola (timeout de 1 segundo)
                if not self.cola_replica.empty():
                    operacion = self.cola_replica.get(timeout=1)
                    self._ejecutar_en_replica(operacion)
                else:
                    time.sleep(0.1)  # Evitar consumo excesivo de CPU
            except Exception as e:
                print(f"❌ Error en replicación: {e}")
    
    def _ejecutar_en_replica(self, operacion):
        """
        Ejecuta una operación en la base de datos réplica.
        
        Args:
            operacion: Diccionario con tipo de operación y parámetros
        """
        try:
            conn = self._conectar_bd(self.bd_replica)
            cursor = conn.cursor()
            
            tipo = operacion['tipo']
            
            if tipo == 'devolver':
                # Actualizar disponibilidad del libro
                cursor.execute("""
                    UPDATE libros 
                    SET ejemplares_disponibles = ejemplares_disponibles + 1
                    WHERE codigo = ?
                """, (operacion['codigo_libro'],))
                
                # Eliminar el préstamo
                cursor.execute("""
                    DELETE FROM prestamos
                    WHERE codigo_libro = ? AND usuario = ?
                """, (operacion['codigo_libro'], operacion['usuario']))
                
            elif tipo == 'renovar':
                # Actualizar fecha de devolución y contador de renovaciones
                cursor.execute("""
                    UPDATE prestamos
                    SET fecha_devolucion = ?, renovaciones = renovaciones + 1
                    WHERE codigo_libro = ? AND usuario = ?
                """, (operacion['nueva_fecha'], operacion['codigo_libro'], operacion['usuario']))
                
            elif tipo == 'prestar':
                # Reducir ejemplares disponibles
                cursor.execute("""
                    UPDATE libros
                    SET ejemplares_disponibles = ejemplares_disponibles - 1
                    WHERE codigo = ?
                """, (operacion['codigo_libro'],))
                
                # Registrar préstamo
                cursor.execute("""
                    INSERT INTO prestamos (codigo_libro, usuario, fecha_prestamo, fecha_devolucion, renovaciones, sede)
                    VALUES (?, ?, ?, ?, 0, ?)
                """, (operacion['codigo_libro'], operacion['usuario'], 
                      operacion['fecha_prestamo'], operacion['fecha_devolucion'], self.sede))
            
            # Registrar en log
            cursor.execute("""
                INSERT INTO log_operaciones (tipo_operacion, codigo_libro, usuario, fecha, resultado, sede)
                VALUES (?, ?, ?, ?, 'OK', ?)
            """, (tipo, operacion['codigo_libro'], operacion['usuario'], 
                  datetime.now().strftime("%Y-%m-%d %H:%M:%S"), self.sede))
            
            conn.commit()
            conn.close()
            
            print(f"  ✓ Réplica actualizada: {tipo} - Libro {operacion['codigo_libro']}")
            
        except Exception as e:
            print(f"  ❌ Error actualizando réplica: {e}")
    
    def verificar_disponibilidad(self, codigo_libro):
        """
        Verifica si hay ejemplares disponibles de un libro.
        
        Args:
            codigo_libro: Código del libro a verificar
            
        Returns:
            dict: Información del libro y disponibilidad
        """
        try:
            conn = self._conectar_bd(self.bd_principal)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT codigo, titulo, autor, ejemplares_disponibles
                FROM libros
                WHERE codigo = ? AND sede = ?
            """, (codigo_libro, self.sede))
            
            resultado = cursor.fetchone()
            conn.close()
            
            if resultado:
                return {
                    'existe': True,
                    'disponible': resultado['ejemplares_disponibles'] > 0,
                    'ejemplares_disponibles': resultado['ejemplares_disponibles'],
                    'titulo': resultado['titulo'],
                    'autor': resultado['autor']
                }
            else:
                return {'existe': False, 'disponible': False}
                
        except Exception as e:
            print(f"❌ Error verificando disponibilidad: {e}")
            return {'existe': False, 'disponible': False, 'error': str(e)}
    
    def registrar_prestamo(self, codigo_libro, usuario):
        """
        Registra un nuevo préstamo en la BD principal y encola para réplica.
        
        Args:
            codigo_libro: Código del libro
            usuario: Identificador del usuario
            
        Returns:
            dict: Resultado de la operación
        """
        try:
            conn = self._conectar_bd(self.bd_principal)
            cursor = conn.cursor()
            
            # Verificar disponibilidad y actualizar en una transacción
            cursor.execute("BEGIN TRANSACTION")
            
            cursor.execute("""
                SELECT ejemplares_disponibles FROM libros
                WHERE codigo = ? AND sede = ?
            """, (codigo_libro, self.sede))
            
            resultado = cursor.fetchone()
            
            if not resultado or resultado['ejemplares_disponibles'] <= 0:
                conn.rollback()
                conn.close()
                return {'exito': False, 'mensaje': 'No hay ejemplares disponibles'}
            
            # Actualizar disponibilidad
            cursor.execute("""
                UPDATE libros
                SET ejemplares_disponibles = ejemplares_disponibles - 1
                WHERE codigo = ?
            """, (codigo_libro,))
            
            # Registrar préstamo
            fecha_prestamo = datetime.now()
            fecha_devolucion = fecha_prestamo + timedelta(days=14)
            
            cursor.execute("""
                INSERT INTO prestamos (codigo_libro, usuario, fecha_prestamo, fecha_devolucion, renovaciones, sede)
                VALUES (?, ?, ?, ?, 0, ?)
            """, (codigo_libro, usuario, 
                  fecha_prestamo.strftime("%Y-%m-%d %H:%M:%S"),
                  fecha_devolucion.strftime("%Y-%m-%d %H:%M:%S"),
                  self.sede))
            
            # Registrar en log
            cursor.execute("""
                INSERT INTO log_operaciones (tipo_operacion, codigo_libro, usuario, fecha, resultado, sede)
                VALUES ('prestar', ?, ?, ?, 'OK', ?)
            """, (codigo_libro, usuario, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), self.sede))
            
            conn.commit()
            conn.close()
            
            # Encolar para replicación asíncrona
            self.cola_replica.put({
                'tipo': 'prestar',
                'codigo_libro': codigo_libro,
                'usuario': usuario,
                'fecha_prestamo': fecha_prestamo.strftime("%Y-%m-%d %H:%M:%S"),
                'fecha_devolucion': fecha_devolucion.strftime("%Y-%m-%d %H:%M:%S")
            })
            
            return {
                'exito': True,
                'fecha_devolucion': fecha_devolucion.strftime("%Y-%m-%d %H:%M:%S")
            }
            
        except Exception as e:
            print(f"❌ Error registrando préstamo: {e}")
            return {'exito': False, 'mensaje': str(e)}
    
    def registrar_devolucion(self, codigo_libro, usuario):
        """
        Registra la devolución de un libro.
        
        Args:
            codigo_libro: Código del libro
            usuario: Identificador del usuario
        """
        try:
            conn = self._conectar_bd(self.bd_principal)
            cursor = conn.cursor()
            
            # Actualizar disponibilidad
            cursor.execute("""
                UPDATE libros
                SET ejemplares_disponibles = ejemplares_disponibles + 1
                WHERE codigo = ?
            """, (codigo_libro,))
            
            # Eliminar préstamo
            cursor.execute("""
                DELETE FROM prestamos
                WHERE codigo_libro = ? AND usuario = ?
            """, (codigo_libro, usuario))
            
            # Registrar en log
            cursor.execute("""
                INSERT INTO log_operaciones (tipo_operacion, codigo_libro, usuario, fecha, resultado, sede)
                VALUES ('devolver', ?, ?, ?, 'OK', ?)
            """, (codigo_libro, usuario, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), self.sede))
            
            conn.commit()
            conn.close()
            
            # Encolar para réplica
            self.cola_replica.put({
                'tipo': 'devolver',
                'codigo_libro': codigo_libro,
                'usuario': usuario
            })
            
            print(f"  ✓ Devolución registrada: Libro {codigo_libro}")
            
        except Exception as e:
            print(f"❌ Error registrando devolución: {e}")
    
    def registrar_renovacion(self, codigo_libro, usuario, nueva_fecha):
        """
        Registra la renovación de un préstamo.
        
        Args:
            codigo_libro: Código del libro
            usuario: Identificador del usuario
            nueva_fecha: Nueva fecha de devolución
        """
        try:
            conn = self._conectar_bd(self.bd_principal)
            cursor = conn.cursor()
            
            # Actualizar fecha y contador de renovaciones
            cursor.execute("""
                UPDATE prestamos
                SET fecha_devolucion = ?, renovaciones = renovaciones + 1
                WHERE codigo_libro = ? AND usuario = ?
            """, (nueva_fecha, codigo_libro, usuario))
            
            # Registrar en log
            cursor.execute("""
                INSERT INTO log_operaciones (tipo_operacion, codigo_libro, usuario, fecha, resultado, sede)
                VALUES ('renovar', ?, ?, ?, 'OK', ?)
            """, (codigo_libro, usuario, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), self.sede))
            
            conn.commit()
            conn.close()
            
            # Encolar para réplica
            self.cola_replica.put({
                'tipo': 'renovar',
                'codigo_libro': codigo_libro,
                'usuario': usuario,
                'nueva_fecha': nueva_fecha
            })
            
            print(f"  ✓ Renovación registrada: Libro {codigo_libro}")
            
        except Exception as e:
            print(f"❌ Error registrando renovación: {e}")
    
    def ejecutar(self):
        """
        Bucle principal que escucha solicitudes de los Actores.
        """
        print(f"\n🚀 Gestor de Almacenamiento {self.sede} esperando solicitudes...\n")
        
        try:
            while self.activo:
                # Esperar solicitud
                mensaje = self.socket_solicitudes.recv_json()
                
                tipo_operacion = mensaje.get('tipo')
                
                # Procesar según tipo de operación
                if tipo_operacion == 'verificar_disponibilidad':
                    resultado = self.verificar_disponibilidad(mensaje['codigo_libro'])
                    self.socket_solicitudes.send_json(resultado)
                    
                elif tipo_operacion == 'registrar_prestamo':
                    resultado = self.registrar_prestamo(mensaje['codigo_libro'], mensaje['usuario'])
                    self.socket_solicitudes.send_json(resultado)
                    
                elif tipo_operacion == 'registrar_devolucion':
                    self.registrar_devolucion(mensaje['codigo_libro'], mensaje['usuario'])
                    self.socket_solicitudes.send_json({'exito': True})
                    
                elif tipo_operacion == 'registrar_renovacion':
                    self.registrar_renovacion(mensaje['codigo_libro'], mensaje['usuario'], mensaje['nueva_fecha'])
                    self.socket_solicitudes.send_json({'exito': True})
                    
                else:
                    self.socket_solicitudes.send_json({'exito': False, 'mensaje': 'Operación no reconocida'})
                    
        except KeyboardInterrupt:
            print("\n\n🛑 Deteniendo Gestor de Almacenamiento...")
        finally:
            self.detener()
    
    def detener(self):
        """Detiene el gestor y cierra conexiones."""
        self.activo = False
        self.socket_solicitudes.close()
        self.context.term()
        print("✓ Gestor de Almacenamiento detenido")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 5:
        print("Uso: python gestor_almacenamiento.py <bd_principal> <bd_replica> <puerto> <sede>")
        print("Ejemplo: python gestor_almacenamiento.py biblioteca.db biblioteca_replica.db 5555 Sede1")
        sys.exit(1)
    
    bd_principal = sys.argv[1]
    bd_replica = sys.argv[2]
    puerto = sys.argv[3]
    sede = sys.argv[4]
    
    gestor = GestorAlmacenamiento(bd_principal, bd_replica, puerto, sede)
    gestor.ejecutar()