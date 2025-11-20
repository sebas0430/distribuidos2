"""
Proceso Solicitante (PS)
Lee requerimientos desde un archivo y los envía al Gestor de Carga.
Soporta tres tipos de operaciones: devolver, renovar y prestar libros.
"""

import zmq
import json
import time
from datetime import datetime
import sys

class ProcesoSolicitante:
    """
    Proceso que envía solicitudes al Gestor de Carga.
    """
    
    def __init__(self, archivo_requerimientos, gestor_carga_url, id_proceso):
        """
        Inicializa el Proceso Solicitante.
        
        Args:
            archivo_requerimientos: Ruta al archivo con los requerimientos
            gestor_carga_url: URL del Gestor de Carga
            id_proceso: Identificador único del proceso
        """
        self.archivo_requerimientos = archivo_requerimientos
        self.gestor_carga_url = gestor_carga_url
        self.id_proceso = id_proceso
        
        # Context de ZeroMQ
        self.context = zmq.Context()
        
        # Socket REQ para comunicarse con el Gestor de Carga
        self.socket_gc = self.context.socket(zmq.REQ)
        self.socket_gc.connect(gestor_carga_url)
        
        # Estadísticas
        self.stats = {
            'devoluciones': 0,
            'renovaciones': 0,
            'prestamos_exitosos': 0,
            'prestamos_fallidos': 0,
            'tiempo_total': 0,
            'tiempos_respuesta': []
        }
        
        print(f"✓ Proceso Solicitante PS-{id_proceso} iniciado")
        print(f"  - Archivo: {archivo_requerimientos}")
        print(f"  - Gestor de Carga: {gestor_carga_url}")
    
    def leer_requerimientos(self):
        """
        Lee los requerimientos desde el archivo.
        
        Returns:
            list: Lista de requerimientos
        """
        requerimientos = []
        
        try:
            with open(self.archivo_requerimientos, 'r', encoding='utf-8') as f:
                for linea_num, linea in enumerate(f, 1):
                    linea = linea.strip()
                    
                    # Ignorar líneas vacías y comentarios
                    if not linea or linea.startswith('#'):
                        continue
                    
                    try:
                        # Formato esperado: TIPO,CODIGO_LIBRO,USUARIO
                        partes = linea.split(',')
                        
                        if len(partes) != 3:
                            print(f"⚠️  Línea {linea_num} ignorada (formato inválido): {linea}")
                            continue
                        
                        tipo, codigo_libro, usuario = [p.strip() for p in partes]
                        
                        # Validar tipo de operación
                        if tipo not in ['devolver', 'renovar', 'prestar']:
                            print(f"⚠️  Línea {linea_num} ignorada (tipo inválido): {tipo}")
                            continue
                        
                        requerimientos.append({
                            'tipo': tipo,
                            'codigo_libro': codigo_libro,
                            'usuario': usuario
                        })
                        
                    except Exception as e:
                        print(f"⚠️  Error en línea {linea_num}: {e}")
                        continue
            
            print(f"✓ {len(requerimientos)} requerimientos cargados desde {self.archivo_requerimientos}")
            return requerimientos
            
        except FileNotFoundError:
            print(f"❌ Error: No se encontró el archivo {self.archivo_requerimientos}")
            return []
        except Exception as e:
            print(f"❌ Error leyendo archivo: {e}")
            return []
    
    def enviar_requerimiento(self, requerimiento):
        """
        Envía un requerimiento al Gestor de Carga y espera respuesta.
        
        Args:
            requerimiento: Diccionario con el requerimiento
            
        Returns:
            dict: Respuesta del Gestor de Carga
        """
        tipo = requerimiento['tipo']
        codigo_libro = requerimiento['codigo_libro']
        usuario = requerimiento['usuario']
        
        # Preparar mensaje
        mensaje = {
            'tipo': tipo,
            'codigo_libro': codigo_libro,
            'usuario': usuario,
            'proceso_id': self.id_proceso,
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # Enviar y medir tiempo de respuesta
        tiempo_inicio = time.time()
        self.socket_gc.send_json(mensaje)
        respuesta = self.socket_gc.recv_json()
        tiempo_respuesta = time.time() - tiempo_inicio
        
        # Guardar tiempo de respuesta (solo para préstamos según requisitos)
        if tipo == 'prestar':
            self.stats['tiempos_respuesta'].append(tiempo_respuesta)
        
        return respuesta, tiempo_respuesta
    
    def procesar_respuesta(self, requerimiento, respuesta, tiempo_respuesta):
        """
        Procesa y muestra la respuesta del Gestor de Carga.
        
        Args:
            requerimiento: Requerimiento enviado
            respuesta: Respuesta recibida
            tiempo_respuesta: Tiempo de respuesta en segundos
        """
        tipo = requerimiento['tipo']
        codigo_libro = requerimiento['codigo_libro']
        usuario = requerimiento['usuario']
        
        # Símbolos para el tipo de operación
        simbolos = {
            'devolver': '⬆️ ',
            'renovar': '🔄',
            'prestar': '📖'
        }
        
        simbolo = simbolos.get(tipo, '📋')
        
        if respuesta.get('exito'):
            print(f"{simbolo} [{tipo.upper()}] OK - Libro: {codigo_libro}, Usuario: {usuario} ({tiempo_respuesta:.3f}s)")
            
            # Actualizar estadísticas
            if tipo == 'devolver':
                self.stats['devoluciones'] += 1
            elif tipo == 'renovar':
                self.stats['renovaciones'] += 1
                print(f"     Nueva fecha: {respuesta.get('nueva_fecha_devolucion', 'N/A')}")
            elif tipo == 'prestar':
                self.stats['prestamos_exitosos'] += 1
                print(f"     Fecha devolución: {respuesta.get('fecha_devolucion', 'N/A')}")
        else:
            print(f"{simbolo} [{tipo.upper()}] FALLO - Libro: {codigo_libro}, Usuario: {usuario}")
            print(f"     Razón: {respuesta.get('mensaje', 'Error desconocido')}")
            
            if tipo == 'prestar':
                self.stats['prestamos_fallidos'] += 1
    
    def mostrar_estadisticas(self):
        """Muestra estadísticas finales del proceso."""
        print("\n" + "="*60)
        print(f"ESTADÍSTICAS DEL PROCESO PS-{self.id_proceso}")
        print("="*60)
        print(f"Devoluciones: {self.stats['devoluciones']}")
        print(f"Renovaciones: {self.stats['renovaciones']}")
        print(f"Préstamos exitosos: {self.stats['prestamos_exitosos']}")
        print(f"Préstamos fallidos: {self.stats['prestamos_fallidos']}")
        print(f"Total operaciones: {sum([self.stats['devoluciones'], self.stats['renovaciones'], self.stats['prestamos_exitosos'], self.stats['prestamos_fallidos']])}")
        
        if self.stats['tiempos_respuesta']:
            tiempos = self.stats['tiempos_respuesta']
            promedio = sum(tiempos) / len(tiempos)
            
            # Calcular desviación estándar
            varianza = sum((t - promedio) ** 2 for t in tiempos) / len(tiempos)
            desv_std = varianza ** 0.5
            
            print(f"\nTiempos de respuesta (préstamos):")
            print(f"  - Promedio: {promedio:.4f}s")
            print(f"  - Desv. Estándar: {desv_std:.4f}s")
            print(f"  - Mínimo: {min(tiempos):.4f}s")
            print(f"  - Máximo: {max(tiempos):.4f}s")
        
        print("="*60 + "\n")
    
    def ejecutar(self, delay_entre_solicitudes=0.1):
        """
        Ejecuta el proceso, leyendo y enviando requerimientos.
        
        Args:
            delay_entre_solicitudes: Tiempo de espera entre solicitudes en segundos
        """
        print(f"\n🚀 PS-{self.id_proceso} iniciando procesamiento de requerimientos...\n")
        
        # Leer requerimientos
        requerimientos = self.leer_requerimientos()
        
        if not requerimientos:
            print("❌ No hay requerimientos para procesar")
            return
        
        tiempo_inicio = time.time()
        
        try:
            for i, req in enumerate(requerimientos, 1):
                print(f"\n[{i}/{len(requerimientos)}] Procesando requerimiento...")
                
                # Enviar requerimiento
                respuesta, tiempo_respuesta = self.enviar_requerimiento(req)
                
                # Procesar respuesta
                self.procesar_respuesta(req, respuesta, tiempo_respuesta)
                
                # Delay entre solicitudes (evitar saturar el sistema)
                if i < len(requerimientos):
                    time.sleep(delay_entre_solicitudes)
            
            tiempo_total = time.time() - tiempo_inicio
            self.stats['tiempo_total'] = tiempo_total
            
            print(f"\n✅ Todos los requerimientos procesados en {tiempo_total:.2f}s")
            self.mostrar_estadisticas()
            
        except KeyboardInterrupt:
            print("\n\n🛑 Proceso interrumpido por el usuario")
            self.mostrar_estadisticas()
        finally:
            self.detener()
    
    def detener(self):
        """Detiene el proceso y cierra conexiones."""
        self.socket_gc.close()
        self.context.term()
        print(f"✓ Proceso PS-{self.id_proceso} detenido")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Uso: python proceso_solicitante.py <archivo_requerimientos> <url_gestor_carga> <id_proceso>")
        print("Ejemplo: python proceso_solicitante.py requerimientos.txt tcp://10.43.103.177:5550 PS01")
        sys.exit(1)
    
    archivo_requerimientos = sys.argv[1]
    url_gestor_carga = sys.argv[2]
    id_proceso = sys.argv[3]
    
    # Delay opcional entre solicitudes (default: 0.1s)
    delay = float(sys.argv[4]) if len(sys.argv) > 4 else 0.1
    
    ps = ProcesoSolicitante(archivo_requerimientos, url_gestor_carga, id_proceso)
    ps.ejecutar(delay_entre_solicitudes=delay)