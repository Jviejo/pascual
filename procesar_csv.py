#!/usr/bin/env python3
"""
Script para procesar archivos CSV de facturación
- Cambia puntos decimales por comas en importes
- Separa registros con y sin cruce (campo CUENTA vacío)
- Lee de carpeta 'export' y guarda en carpeta 'import'
"""

import os
import csv
import sys
import re
from typing import Dict, Optional

def crear_carpetas():
    """Crear carpetas export e import si no existen"""
    if not os.path.exists('export'):
        os.makedirs('export')
        print("Carpeta 'export' creada")

    if not os.path.exists('import'):
        os.makedirs('import')
        print("Carpeta 'import' creada")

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

def leer_clientes(archivo_clientes: str) -> Dict[str, str]:
    """
    Lee el archivo CLIENTES.csv y crea un diccionario CNIF -> CUENTA

    Args:
        archivo_clientes: Ruta al archivo CLIENTES.csv

    Returns:
        Diccionario con CNIF como clave y CUENTA como valor
    """
    clientes = {}

    if not os.path.exists(archivo_clientes):
        print(f"Advertencia: No se encuentra el archivo {archivo_clientes}")
        return clientes

    try:
        with open(archivo_clientes, 'r', encoding='iso-8859-1') as archivo:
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

def cambiar_decimal(valor):
    """Cambia punto decimal por coma"""
    if isinstance(valor, str) and '.' in valor:
        # Verificar si es un número (puede tener signo negativo)
        try:
            float(valor)
            return valor.replace('.', ',')
        except ValueError:
            return valor
    return valor

def procesar_archivo(nombre_archivo):
    """Procesa el archivo CSV"""
    # Asegurar que el nombre tiene extensión .csv
    if not nombre_archivo.endswith('.csv'):
        nombre_archivo += '.csv'

    archivo_entrada = os.path.join('export', nombre_archivo)
    archivo_salida = os.path.join('import', nombre_archivo)

    # Crear nombre del archivo de errores: ORIGEN.csv -> ORIGEN_ERRORES.csv
    nombre_base = nombre_archivo.replace('.csv', '')
    archivo_errores = os.path.join('import', f'{nombre_base}_ERRORES.csv')

    if not os.path.exists(archivo_entrada):
        print(f"Error: No se encuentra el archivo {archivo_entrada}")
        return

    # Cargar diccionario de clientes para el merge
    archivo_clientes = 'CLIENTES.csv'
    clientes = leer_clientes(archivo_clientes)

    # Verificar si hay un archivo con CNIFs sin cuenta
    archivo_sin_cuenta = nombre_archivo.replace('.csv', '_SIN_CUENTA.csv')
    archivo_sin_cuenta_path = os.path.join('export', archivo_sin_cuenta)
    cnifs_sin_cuenta = set()

    if os.path.exists(archivo_sin_cuenta_path):
        print(f"Encontrado archivo de CNIFs sin cuenta: {archivo_sin_cuenta}")
        try:
            with open(archivo_sin_cuenta_path, 'r', encoding='iso-8859-1', newline='') as f:
                for line in f:
                    cnif = line.strip()
                    if cnif:
                        cnifs_sin_cuenta.add(normalizar_dni(cnif))
        except Exception as e:
            print(f"Error leyendo archivo sin cuenta: {e}")

    registros_ok = []
    registros_error_originales = []  # Para guardar registros originales sin cuenta
    matches_normalizados = 0
    registros_mejorados = 0
    total_registros_procesados = 0

    # Primero leer todas las líneas del archivo para preservar el formato original
    with open(archivo_entrada, 'r', encoding='iso-8859-1') as f:
        lineas_originales = f.readlines()

    # Validar que todas las líneas tengan el mismo número de campos
    print("Validando formato del archivo...")
    num_campos_esperado = None
    lineas_incorrectas = []

    for i, linea in enumerate(lineas_originales):
        linea = linea.strip()
        if not linea:  # Saltar líneas vacías
            continue

        # Contar campos usando el delimitador ';'
        campos = linea.count(';') + 1

        if num_campos_esperado is None:
            num_campos_esperado = campos
            print(f"Número de campos esperado (basado en línea 1): {num_campos_esperado}")

        if campos != num_campos_esperado:
            lineas_incorrectas.append({
                'numero': i + 1,
                'campos': campos,
                'linea': linea
            })

    # Si hay líneas incorrectas, mostrarlas y no continuar
    if lineas_incorrectas:
        print(f"\nERROR: Se encontraron {len(lineas_incorrectas)} líneas con número incorrecto de campos:")
        print(f"Se esperaban {num_campos_esperado} campos en todas las líneas.\n")

        for error in lineas_incorrectas:
            print(f"Línea {error['numero']}: {error['campos']} campos")
            print(f"Contenido: {error['linea'][:100]}{'...' if len(error['linea']) > 100 else ''}")
            print()

        print("Por favor, corrija el archivo antes de continuar.")
        return

    print(f"✓ Validación exitosa: {len(lineas_originales)} líneas con {num_campos_esperado} campos cada una")

    with open(archivo_entrada, 'r', encoding='iso-8859-1', newline='') as f:
        reader = csv.DictReader(f, delimiter=';')
        encabezados = reader.fieldnames

        # Definir encabezados específicos para el archivo de salida
        encabezados_salida = ['CUENTA', 'FACTURA', 'FECHA', 'BASEIVA', 'IMPORTEIVA', 'TIPOIVA']

        for index, row in enumerate(reader):
            total_registros_procesados += 1

            # Debug: mostrar cada 100 registros procesados
            if total_registros_procesados % 100 == 0:
                print(f"Procesando registro {total_registros_procesados}...")

            # Cambiar decimales de punto a coma en campos numéricos
            for campo in ['BASEIVA', 'IMPORTEIVA']:
                if campo in row:
                    row[campo] = cambiar_decimal(row[campo])

            # El archivo de entrada no tiene campo CUENTA, hay que obtenerlo del merge con CLIENTES.csv
            # El CNIF está en el campo FNIF
            cnif_para_merge = row.get('FNIF', '').strip()

            # Hacer el merge con CLIENTES.csv para obtener la cuenta
            cuenta_encontrada = ''
            if cnif_para_merge and clientes:
                cnif_normalizado = normalizar_dni(cnif_para_merge)
                cuenta_encontrada = clientes.get(cnif_normalizado, '')

                if cuenta_encontrada:
                    # Solo contar como "mejorado" si realmente se encontró una cuenta
                    registros_mejorados += 1
                    # Solo contar como "normalizado" si el CNIF cambió durante la normalización
                    if cnif_para_merge != cnif_normalizado:
                        matches_normalizados += 1
                    print(f"Merge exitoso: {cnif_para_merge} -> {cnif_normalizado} -> {cuenta_encontrada}")
                else:
                    # Debug: mostrar CNIFs que no hacen match
                    print(f"Sin match: {cnif_para_merge} -> {cnif_normalizado}")

            # Mapear campos del archivo origen a campos de salida (igual que en procesar_facturas.py)
            fnumero = row.get('FNUMERO', '').strip()
            fserie = row.get('FSERIE', '').strip()
            ffecha = row.get('FFECHA', '').strip()
            fbase = row.get('FBASE', '').strip()
            fiva = row.get('FIVA', '').strip()

            # Calcular importe IVA (sumar FCUOTAIVA1 + FCUOTAIVA2 + FCUOTAIVA3 + FCUOTAIVA0)
            fcuotaiva1 = row.get('FCUOTAIVA1', '').strip()
            fcuotaiva2 = row.get('FCUOTAIVA2', '').strip()
            fcuotaiva3 = row.get('FCUOTAIVA3', '').strip()
            fcuotaiva0 = row.get('FCUOTAIVA0', '').strip()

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

            # Convertir formato de fecha de DD-MM-YYYY a DD/MM/YYYY
            fecha_formateada = ffecha.replace('-', '/') if ffecha else ''

            # Crear número de factura combinando serie y número
            numero_factura = f"{fserie}{fnumero.replace(',00', '')}" if fserie and fnumero else fnumero.replace(',00', '')

            # Determinar tipo IVA basado en el porcentaje
            tipo_iva = '03'  # Por defecto
            if fiva:
                if '21,00' in fiva:
                    tipo_iva = '03'
                elif '10,00' in fiva:
                    tipo_iva = '02'
                elif '4,00' in fiva:
                    tipo_iva = '01'

            # Crear registro de salida con los campos específicos requeridos
            registro_salida = {
                'CUENTA': cuenta_encontrada,
                'FACTURA': numero_factura,
                'FECHA': fecha_formateada,
                'BASEIVA': fbase if fbase else '0,00',  # Mantener formato con coma
                'IMPORTEIVA': importe_iva if importe_iva else '0,00',  # Mantener formato con coma
                'TIPOIVA': tipo_iva
            }

            # Separar registros con y sin cruce después del merge
            if not cuenta_encontrada:
                # Guardar la línea original completa con formato preservado
                linea_original = lineas_originales[index + 1].strip()  # +1 porque el índice 0 es el encabezado
                registros_error_originales.append(linea_original)
            else:
                registros_ok.append(registro_salida)  # Guardar el registro transformado

    # Escribir archivo principal (con cruce)
    with open(archivo_salida, 'w', encoding='iso-8859-1', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=encabezados_salida, delimiter=';')
        writer.writeheader()
        writer.writerows(registros_ok)

    print(f"\nProcesamiento completado:")
    print(f"- Total de registros en archivo fuente: {len(lineas_originales) - 1}")  # -1 para excluir cabecera
    print(f"- Total de registros procesados: {total_registros_procesados}")
    print(f"- Archivo procesado: {archivo_salida} ({len(registros_ok)} registros)")
    print(f"- Registros mejorados con merge: {registros_mejorados}")
    print(f"- Matches logrados gracias a normalización: {matches_normalizados}")

    # Verificar si hay registros perdidos
    registros_perdidos = (len(lineas_originales) - 1) - total_registros_procesados
    if registros_perdidos > 0:
        print(f"- ADVERTENCIA: {registros_perdidos} registros no fueron procesados")

    # Escribir archivo de errores (sin cruce) solo si hay registros
    if registros_error_originales:
        with open(archivo_errores, 'w', encoding='iso-8859-1') as f:
            # Escribir el encabezado original con formato preservado
            f.write(lineas_originales[0])
            # Escribir cada línea de error con formato original preservado
            for linea in registros_error_originales:
                f.write(linea + '\n')
        print(f"- Archivo de errores: {archivo_errores} ({len(registros_error_originales)} registros)")
    else:
        print("- No se encontraron registros sin cruce")

def main():
    """Función principal"""
    crear_carpetas()

    while True:
        # Solicitar nombre del archivo
        nombre_archivo = input("Ingrese el nombre del archivo a procesar (ej: ORIGEN): ").strip()

        if not nombre_archivo:
            print("Error: Debe ingresar un nombre de archivo.")
            continue

        # Asegurar que el nombre tiene extensión .csv
        if not nombre_archivo.endswith('.csv'):
            nombre_archivo += '.csv'

        archivo_entrada = os.path.join('export', nombre_archivo)

        if os.path.exists(archivo_entrada):
            procesar_archivo(nombre_archivo.replace('.csv', ''))  # Remover .csv para procesar_archivo
            break
        else:
            print(f"Error: No se encuentra el archivo {archivo_entrada}")
            print("Archivos disponibles en la carpeta 'export':")
            try:
                archivos_export = [f for f in os.listdir('export') if f.endswith('.csv')]
                if archivos_export:
                    for archivo in archivos_export:
                        print(f"  - {archivo}")
                else:
                    print("  (No hay archivos CSV en la carpeta 'export')")
            except Exception as e:
                print(f"  Error al listar archivos: {e}")
            print("Por favor, intente nuevamente.\n")

if __name__ == "__main__":
    main()