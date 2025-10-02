#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para procesar facturas desde ORIGEN.csv usando CLIENTES.csv
para obtener la CUENTA correspondiente a cada CNIF y generar DESTINOSALIDA.csv
"""

import csv
import os
import re
from typing import Dict, Optional

def normalizar_dni(dni: str) -> str:
    """
    Normaliza un DNI/CNIF para mejorar el matching entre tablas
    
    Args:
        dni: DNI/CNIF a normalizar
        
    Returns:
        DNI normalizado
    """
    if not dni:
        return ""
    
    # Convertir a mayúsculas
    dni = dni.upper().strip()
    
    # Remover espacios
    dni = dni.replace(" ", "")
    
    # Remover guiones
    dni = dni.replace("-", "")
    
    # Remover puntos
    dni = dni.replace(".", "")
    
    # Para DNIs que empiecen con letra seguida de guión (ej: B-12345678)
    # Remover el guión y dejar solo la letra y números
    if re.match(r'^[A-Z]-?\d+$', dni):
        dni = re.sub(r'^([A-Z])-?(\d+)$', r'\1\2', dni)
    
    # Para casos como "E-02484319" -> "E02484319"
    if re.match(r'^[A-Z]-?\d+$', dni):
        dni = re.sub(r'^([A-Z])-?(\d+)$', r'\1\2', dni)
    
    return dni

def generar_archivo_sin_cuenta(facturas_sin_cuenta: list, archivo_salida: str):
    """
    Genera un archivo CSV con las facturas que no tienen cuenta asignada
    
    Args:
        facturas_sin_cuenta: Lista de diccionarios con información de facturas sin cuenta
        archivo_salida: Ruta del archivo de salida
    """
    try:
        with open(archivo_salida, 'w', encoding='utf-8', newline='') as archivo:
            campos = ['CNIF_ORIGINAL', 'CNIF_NORMALIZADO', 'FACTURA', 'NOMBRE', 'FECHA', 'BASEIVA', 'IMPORTEIVA']
            escritor = csv.DictWriter(archivo, fieldnames=campos, delimiter=';')
            
            # Escribir encabezado
            escritor.writeheader()
            
            # Escribir cada factura sin cuenta
            for factura in facturas_sin_cuenta:
                escritor.writerow(factura)
                
        print(f"Archivo de facturas sin cuenta generado: {archivo_salida}")
        
    except Exception as e:
        print(f"Error al generar archivo de facturas sin cuenta: {e}")

def leer_clientes(archivo_clientes: str) -> Dict[str, str]:
    """
    Lee el archivo CLIENTES.csv y crea un diccionario CNIF -> CUENTA
    
    Args:
        archivo_clientes: Ruta al archivo CLIENTES.csv
        
    Returns:
        Diccionario con CNIF como clave y CUENTA como valor
    """
    clientes = {}
    
    try:
        with open(archivo_clientes, 'r', encoding='latin-1') as archivo:
            # Usar punto y coma como delimitador
            lector = csv.DictReader(archivo, delimiter=';')
            
            for fila in lector:
                cnif = fila.get('CNIF', '').strip()
                codigo = fila.get('CODIGO', '').strip()
                
                # Solo agregar si ambos campos tienen valor
                if cnif and codigo:
                    # Normalizar el CNIF antes de agregarlo
                    cnif_normalizado = normalizar_dni(cnif)
                    clientes[cnif_normalizado] = codigo
                    
        print(f"Se cargaron {len(clientes)} clientes desde {archivo_clientes}")
        
    except Exception as e:
        print(f"Error al leer el archivo de clientes: {e}")
        
    return clientes

def procesar_facturas(archivo_origen: str, archivo_clientes: str, archivo_destino: str):
    """
    Procesa las facturas del archivo origen y genera el archivo destino
    
    Args:
        archivo_origen: Ruta al archivo ORIGEN.csv
        archivo_clientes: Ruta al archivo CLIENTES.csv  
        archivo_destino: Ruta al archivo DESTINOSALIDA.csv
    """
    
    # Cargar diccionario de clientes
    clientes = leer_clientes(archivo_clientes)
    
    if not clientes:
        print("No se pudieron cargar los clientes. Terminando ejecución.")
        return
    
    facturas_procesadas = 0
    facturas_sin_cuenta = 0
    matches_normalizados = 0
    cnifs_originales = {}  # Para tracking de normalización
    facturas_sin_cuenta_list = []  # Para guardar facturas sin cuenta
    
    try:
        with open(archivo_origen, 'r', encoding='latin-1') as archivo_entrada:
            # Leer archivo origen con punto y coma como delimitador
            lector = csv.DictReader(archivo_entrada, delimiter=';')
            
            with open(archivo_destino, 'w', encoding='utf-8', newline='') as archivo_salida:
                # Crear el archivo de salida con el formato del DESTINO.csv
                campos_salida = ['CUENTA', 'FACTURA', 'FECHA', 'BASEIVA', 'IMPORTEIVA', 'TIPOIVA']
                escritor = csv.DictWriter(archivo_salida, fieldnames=campos_salida, delimiter=';')
                
                # Escribir encabezado
                escritor.writeheader()
                
                for fila in lector:
                    # Obtener datos de la fila
                    fnif = fila.get('FNIF', '').strip()
                    fnumero = fila.get('FNUMERO', '').strip()
                    ffecha = fila.get('FFECHA', '').strip()
                    fbase = fila.get('FBASE', '').strip()
                    firpf = fila.get('FIRPF', '').strip()
                    fiva = fila.get('FIVA', '').strip()
                    
                    # Normalizar el CNIF del origen y buscar la cuenta correspondiente
                    fnif_normalizado = normalizar_dni(fnif)
                    cuenta = clientes.get(fnif_normalizado, '')
                    
                    # Formatear datos para salida
                    # Convertir formato de fecha de DD-MM-YYYY a DD/MM/YYYY
                    fecha_formateada = ffecha.replace('-', '/') if ffecha else ''
                    
                    # Crear número de factura combinando serie y número
                    # Del archivo origen, la serie está en FSERIE y el número en FNUMERO
                    fserie = fila.get('FSERIE', '').strip()
                    numero_factura = f"{fserie}{fnumero.replace(',00', '')}" if fserie and fnumero else fnumero.replace(',00', '')
                    
                    # Calcular importe IVA (sumar FCUOTAIVA1 + FCUOTAIVA2 + FCUOTAIVA3 + FCUOTAIVA0)
                    fcuotaiva1 = fila.get('FCUOTAIVA1', '').strip()
                    fcuotaiva2 = fila.get('FCUOTAIVA2', '').strip()
                    fcuotaiva3 = fila.get('FCUOTAIVA3', '').strip()
                    fcuotaiva0 = fila.get('FCUOTAIVA0', '').strip()
                    
                    # Convertir valores a float y sumar
                    total_iva = 0.0
                    try:
                        if fcuotaiva1: total_iva += float(fcuotaiva1.replace(',', '.'))
                        if fcuotaiva2: total_iva += float(fcuotaiva2.replace(',', '.'))
                        if fcuotaiva3: total_iva += float(fcuotaiva3.replace(',', '.'))
                        if fcuotaiva0: total_iva += float(fcuotaiva0.replace(',', '.'))
                    except ValueError:
                        total_iva = 0.0
                    
                    importe_iva = f"{total_iva:.2f}".replace('.', ',')
                    
                    # Determinar tipo IVA basado en el porcentaje
                    # FIVA contiene el porcentaje (21,00, 10,00, 4,00, etc.)
                    tipo_iva = '03'  # Por defecto
                    if fiva:
                        if '21,00' in fiva:
                            tipo_iva = '03'
                        elif '10,00' in fiva:
                            tipo_iva = '02'
                        elif '4,00' in fiva:
                            tipo_iva = '01'
                    
                    # Crear fila de salida
                    fila_salida = {
                        'CUENTA': cuenta,
                        'FACTURA': numero_factura,
                        'FECHA': fecha_formateada,
                        'BASEIVA': fbase.replace(',', '.') if fbase else '0,00',
                        'IMPORTEIVA': importe_iva.replace(',', '.') if importe_iva else '0,00',
                        'TIPOIVA': tipo_iva
                    }
                    
                    # Escribir fila
                    escritor.writerow(fila_salida)
                    
                    facturas_procesadas += 1
                    if not cuenta:
                        facturas_sin_cuenta += 1
                        # Guardar información de la factura sin cuenta
                        facturas_sin_cuenta_list.append({
                            'CNIF_ORIGINAL': fnif,
                            'CNIF_NORMALIZADO': fnif_normalizado,
                            'FACTURA': numero_factura,
                            'NOMBRE': fila.get('FNOMBRE', '').strip(),
                            'FECHA': fecha_formateada,
                            'BASEIVA': fbase.replace(',', '.') if fbase else '0,00',
                            'IMPORTEIVA': importe_iva.replace(',', '.') if importe_iva else '0,00'
                        })
                    else:
                        # Verificar si el match fue gracias a la normalización
                        if fnif != fnif_normalizado:
                            matches_normalizados += 1
                            cnifs_originales[fnif] = fnif_normalizado
                    
                    # Mostrar progreso cada 50 facturas
                    if facturas_procesadas % 50 == 0:
                        print(f"Procesadas {facturas_procesadas} facturas...")
        
        print(f"\nProcesamiento completado:")
        print(f"- Total de facturas procesadas: {facturas_procesadas}")
        print(f"- Facturas sin cuenta encontrada: {facturas_sin_cuenta}")
        print(f"- Facturas con cuenta encontrada: {facturas_procesadas - facturas_sin_cuenta}")
        print(f"- Matches logrados gracias a normalización: {matches_normalizados}")
        print(f"- Archivo generado: {archivo_destino}")
        
        # Mostrar algunos ejemplos de normalización si los hay
        if cnifs_originales:
            print(f"\nEjemplos de CNIFs normalizados:")
            for original, normalizado in list(cnifs_originales.items())[:5]:
                print(f"  '{original}' -> '{normalizado}'")
        
        # Generar archivo con facturas sin cuenta
        if facturas_sin_cuenta_list:
            archivo_sin_cuenta = archivo_destino.replace('.csv', '_SIN_CUENTA.csv')
            generar_archivo_sin_cuenta(facturas_sin_cuenta_list, archivo_sin_cuenta)
            print(f"- Archivo de facturas sin cuenta: {archivo_sin_cuenta}")
        
    except Exception as e:
        print(f"Error durante el procesamiento: {e}")

def main():
    """Función principal"""
    
    # Definir rutas de archivos
    directorio_actual = os.path.dirname(os.path.abspath(__file__))
    
    archivo_origen = os.path.join(directorio_actual, 'ORIGEN.csv')
    archivo_clientes = os.path.join(directorio_actual, 'CLIENTES.csv')
    archivo_destino = os.path.join(directorio_actual, 'DESTINOSALIDA.csv')
    
    # Verificar que los archivos de entrada existen
    if not os.path.exists(archivo_origen):
        print(f"Error: No se encuentra el archivo {archivo_origen}")
        return
        
    if not os.path.exists(archivo_clientes):
        print(f"Error: No se encuentra el archivo {archivo_clientes}")
        return
    
    print("Iniciando procesamiento de facturas...")
    print(f"Archivo origen: {archivo_origen}")
    print(f"Archivo clientes: {archivo_clientes}")
    print(f"Archivo destino: {archivo_destino}")
    print("-" * 50)
    
    # Procesar archivos
    procesar_facturas(archivo_origen, archivo_clientes, archivo_destino)

if __name__ == "__main__":
    main()
