# Procesador CSV - Sistema de Mapeo CNIF a CUENTA

## 📋 Descripción

Este proyecto incluye un script para procesar archivos CSV de facturación:
- **`procesar_csv.py`** - Procesador genérico de archivos CSV con mapeo de cuentas

Utiliza un archivo de clientes (`CLIENTES.csv`) para mapear CNIFs a códigos de cuenta, generando archivos de salida con formato estandarizado.

## 🎯 Objetivo

- Procesar archivos CSV de facturación desde carpeta `export/`
- Mapear cada CNIF a su código de cuenta correspondiente usando `CLIENTES.csv`
- Generar archivos de salida con formato estandarizado en carpeta `import/`
- Separar registros con cuenta encontrada de los que requieren revisión manual
- Validar integridad del formato de archivos antes del procesamiento

## 📁 Estructura del Proyecto

### Carpetas
- **`export/`** - Carpeta de archivos de entrada (se crea automáticamente)
- **`import/`** - Carpeta de archivos procesados (se crea automáticamente)

### Archivos de Entrada
- **`export/ARCHIVO.csv`** - Archivo con registros a procesar (formato configurable)
- **`CLIENTES.csv`** - Archivo con la relación CNIF → CUENTA

### Archivos de Salida
- **`import/ARCHIVO.csv`** - Archivo principal con registros procesados (con cuenta)
- **`import/ARCHIVO_ERRORES.csv`** - Archivo con registros sin cuenta (formato original preservado)

### Script
- **`procesar_csv.py`** - Script genérico para procesar cualquier archivo CSV

## 🔧 Funcionalidades Implementadas

### 1. Validaciones de Integridad
**Validación de formato de archivo:**
- Verificación de que todas las líneas tengan el mismo número de campos
- Detección y reporte de líneas malformadas con número y contenido
- Detención del procesamiento si se encuentran inconsistencias
- Conteo de campos usando delimitador ';'

**Validación de archivos:**
- Verificación de existencia de archivos de entrada
- Listado de archivos disponibles en caso de error
- Reintento automático si el archivo no existe
- Validación de nombres de archivo vacíos

**Validación de datos:**
- Verificación de campos requeridos (CNIF, campos numéricos)
- Manejo seguro de conversiones de tipos de datos
- Validación de rangos de valores numéricos

### 2. Normalización de DNIs/CNIFs
La función `normalizar_dni()` mejora significativamente el matching entre tablas:

**Transformaciones aplicadas:**
- Conversión a mayúsculas
- Eliminación de espacios, guiones y puntos
- Manejo de casos especiales como:
  - `74007923-H` → `74007923H`
  - `E-02484319` → `E02484319`
  - `B-53718557` → `B53718557`

### 3. Procesamiento de Datos
- Lectura de archivos CSV con codificación `iso-8859-1`
- Delimitador: punto y coma (`;`)
- Cálculo automático del IVA total (suma de FCUOTAIVA0-3)
- Formateo de fechas (DD-MM-YYYY → DD/MM/YYYY)
- Generación de números de factura (serie + número)
- Preservación del formato original en archivos de error
- Manejo de decimales con coma como separador

### 4. Mapeo Inteligente de Cuentas
- Búsqueda automática de CNIF en campos del archivo
- Normalización antes del matching
- Asignación de cuenta correspondiente desde CLIENTES.csv
- Separación automática de registros con/sin cuenta
- Contadores de estadísticas detalladas

### 5. Gestión de Archivos de Salida
**Archivo principal (import/ARCHIVO.csv):**
- Formato: `CUENTA;FACTURA;FECHA;BASEIVA;IMPORTEIVA;TIPOIVA`
- Solo registros con cuenta encontrada
- Decimales con formato de coma

**Archivo de errores (import/ARCHIVO_ERRORES.csv):**
- Formato original preservado con comillas
- Solo registros sin cuenta encontrada
- Mantiene todos los campos del archivo original

## 🏗️ Estructura de Archivos de Salida

### Archivo Principal (import/ARCHIVO.csv)
```
CUENTA;FACTURA;FECHA;BASEIVA;IMPORTEIVA;TIPOIVA
43001196;A1;01/07/2025;20,58;4,32;03
43001886;A2;01/07/2025;32,50;6,83;03
...
```

**Campos:**
- `CUENTA`: Código de cuenta del cliente (obtenido de CLIENTES.csv)
- `FACTURA`: Número de factura (FSERIE + FNUMERO)
- `FECHA`: Fecha en formato DD/MM/YYYY (convertido de DD-MM-YYYY)
- `BASEIVA`: Base imponible (formato con comas decimales)
- `IMPORTEIVA`: Importe del IVA calculado (suma FCUOTAIVA0-3)
- `TIPOIVA`: Tipo de IVA (01=4%, 02=10%, 03=21%)

### Archivo de Errores (import/ARCHIVO_ERRORES.csv)
```
"FNUMERO";"FSERIE";"FNOMBRE";..."FNIF";"FAGENTE"...
"55,00";"A";"E.SELLER CASTELLÓ, S.L.";"B-03033024";"CARLOS"...
```

**Características:**
- Formato original preservado con comillas
- Todos los campos del archivo de entrada
- Solo registros sin cuenta encontrada
- CNIF no encontrado en CLIENTES.csv

## 🚀 Uso del Script

### Requisitos
- Python 3.x
- Archivo `CLIENTES.csv` en el directorio raíz
- Archivos a procesar en carpeta `export/`

### Ejecución
```bash
python3 procesar_csv.py
```

### Flujo de Ejecución
1. **Creación de carpetas:** Se crean automáticamente `export/` e `import/`
2. **Solicitud de archivo:** El programa pide el nombre del archivo a procesar
3. **Validación:** Si el archivo no existe, muestra archivos disponibles y permite reintentar
4. **Validación de formato:** Verifica que todas las líneas tengan el mismo número de campos
5. **Procesamiento:** Mapea CNIFs a cuentas usando CLIENTES.csv
6. **Generación de salida:** Crea archivos procesados y de errores

### Ejemplo de Salida
```
Ingrese el nombre del archivo a procesar (ej: ORIGEN): ORIGEN
Validando formato del archivo...
Número de campos esperado (basado en línea 1): 46
✓ Validación exitosa: 401 líneas con 46 campos cada una
Se cargaron 2046 clientes desde CLIENTES.csv
Procesando registro 100...
Procesando registro 200...
...

Procesamiento completado:
- Total de registros en archivo fuente: 400
- Total de registros procesados: 400
- Archivo procesado: import/ORIGEN.csv (374 registros)
- Registros mejorados con merge: 374
- Matches logrados gracias a normalización: 159
- Archivo de errores: import/ORIGEN_ERRORES.csv (20 registros)
```

## ⚠️ Mensajes de Error y Validaciones

### Error de Archivo No Encontrado
```
Error: No se encuentra el archivo export/ARCHIVO.csv
Archivos disponibles en la carpeta 'export':
  - ORIGEN.csv
  - DATOS.csv
Por favor, intente nuevamente.
```

### Error de Formato Inconsistente
```
ERROR: Se encontraron 3 líneas con número incorrecto de campos:
Se esperaban 46 campos en todas las líneas.

Línea 127: 45 campos
Contenido: "126,00";"A";"EMPRESA TEST";"DIRECCION";"CIUDAD"...

Línea 384: 47 campos
Contenido: "383,00";"A";"OTRA EMPRESA";"DIR";"CIUDAD";"CP"...

Por favor, corrija el archivo antes de continuar.
```

### Registros Sin Cuenta - Debug
```
Sin match: B-03033024 -> B03033024
Sin match: 44751208-Q -> 44751208Q
Merge exitoso: A03012655 -> A03012655 -> 43001771
```

## 🛠️ Características Técnicas

### Codificación y Formato
- **Codificación de entrada:** `iso-8859-1` (compatible con caracteres especiales españoles)
- **Codificación de salida:** `iso-8859-1` (mantiene compatibilidad)
- **Delimitador:** Punto y coma (`;`)
- **Formato de números:** Coma como separador decimal

### Manejo Robusto de Errores
- Validación de existencia de archivos
- Validación de formato de líneas
- Reintento automático en caso de archivo no encontrado
- Preservación de formato original en archivos de error
- Manejo seguro de conversiones de tipos de datos
- Contadores detallados de procesamiento

### Rendimiento y Seguimiento
- Procesamiento en memoria eficiente
- Progreso visual cada 100 registros
- Estadísticas detalladas de matches y normalizaciones
- Verificación de integridad de procesamiento

## 📝 Componentes Técnicos Clave

### Función de Normalización
```python
def normalizar_dni(dni: str) -> str:
    # Convierte a mayúsculas y elimina espacios, guiones, puntos
    # Maneja casos específicos del formato español de CNIFs/DNIs
    return dni.upper().replace(" ", "").replace("-", "").replace(".", "")
```

### Cálculo de IVA
```python
# Suma todos los tipos de cuotas de IVA
total_iva = 0.0
for campo in ['FCUOTAIVA1', 'FCUOTAIVA2', 'FCUOTAIVA3', 'FCUOTAIVA0']:
    if valor := row.get(campo, '').strip():
        total_iva += float(valor.replace(',', '.'))
```

### Mapeo de Tipos de IVA
- `21,00%` → `03` (IVA General)
- `10,00%` → `02` (IVA Reducido)
- `4,00%` → `01` (IVA Súper Reducido)

### Validación de Formato
```python
# Cuenta campos usando delimitador
campos = linea.count(';') + 1
if campos != num_campos_esperado:
    # Reportar línea incorrecta
```

## 🔄 Flujo Completo de Procesamiento

1. **Validación inicial:** Verifica existencia y formato del archivo
2. **Carga de clientes:** Lee y normaliza CNIFs del archivo `CLIENTES.csv`
3. **Validación de integridad:** Comprueba consistencia del número de campos
4. **Procesamiento línea por línea:** Para cada registro:
   - Extrae CNIF del campo FNIF
   - Normaliza el CNIF
   - Busca cuenta en diccionario de clientes
   - Transforma datos al formato de salida
5. **Separación de resultados:** Divide en registros exitosos y errores
6. **Generación de archivos:** Crea archivos de salida con formato apropiado
7. **Reporte final:** Muestra estadísticas detalladas

## 📋 Mantenimiento y Resolución de Problemas

### Para agregar nuevos clientes:
1. Actualizar `CLIENTES.csv` con nuevos CNIFs y códigos de cuenta
2. Re-ejecutar el script para procesar registros pendientes

### Para casos sin cuenta encontrada:
1. Revisar archivo `import/ARCHIVO_ERRORES.csv`
2. Verificar si los CNIFs existen en `CLIENTES.csv`
3. Agregar CNIFs faltantes con sus códigos correspondientes

### Para errores de formato:
1. El script reportará líneas con número incorrecto de campos
2. Corregir el archivo original antes de continuar
3. Verificar que no haya caracteres especiales que rompan el formato


