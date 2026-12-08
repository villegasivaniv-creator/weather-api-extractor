# Extracción Segura de Datos Meteorológicos vía API

## Objetivo Operativo
Automatizar la ingesta diaria de pronósticos meteorológicos desde una API pública hacia un archivo CSV estructurado para **programar alertas operativas y planificación logística según temperatura extrema, precipitaciones y viento**.

## Hipótesis Analíticas (Enfoque Neutro)
- **H1:** Los días con precipitaciones acumuladas mayores a 0 mm presentan una amplitud térmica diaria diferente a los días secos.
- **H2:** Las jornadas con rachas máximas de viento elevadas se asocian con variaciones en la temperatura mínima registrada.

## Justificación del Formato de Salida (`CSV`)
Se seleccionó `data_extracted.csv` sobre JSON porque los datos extraídos responden a un esquema tabular homogéneo (1 fila por fecha), reduce el tamaño de almacenamiento al eliminar repetición de claves y permite carga directa en Python, SQL o herramientas de BI sin pasos de aplanamiento adicionales.

## Diccionario de Datos

### 1. Variables Analíticas Extraídas
| Columna | Tipo | Unidad / Dominio | Descripción |
| :--- | :--- | :--- | :--- |
| `forecast_date` | `string (YYYY-MM-DD)` | Fecha ISO | Fecha correspondiente al pronóstico diario. |
| `location` | `string` | Texto no nulo | Nombre de la localidad configurada en `.env`. |
| `temp_max_c` | `float` | °C | Temperatura máxima diaria estimada a 2 m. |
| `temp_min_c` | `float` | °C | Temperatura mínima diaria estimada a 2 m. |
| `thermal_amplitude_c` | `float` | °C | Variable derivada (`temp_max_c - temp_min_c`). |
| `precipitation_mm` | `float` | mm | Precipitación total acumulada del día. |
| `wind_max_kmh` | `float` | km/h | Velocidad máxima del viento a 10 m. |

### 2. Metadatos de Auditoría
| Columna | Tipo | Descripción |
| :--- | :--- | :--- |
| `extracted_at_utc` | `string (ISO-8601)` | Marca temporal UTC exacta en que se ejecutó la extracción. |

### 3. Campos Crudos Excluidos en la Transformación
| Campo de la API | Motivo de Exclusión |
| :--- | :--- |
| `generationtime_ms` | Métrica interna de latencia del servidor sin valor analítico. |
| `utc_offset_seconds` | Redundante frente a la configuración explícita de `TIMEZONE`. |
| `daily_units` | Metadato de unidades ya estandarizado en los nombres de columnas. |

## Calidad de Datos, Seguridad y Manejo de Errores
- **Tratamiento de nulos y tipos:** Las columnas numéricas se tipan estrictamente como `float` conservando celda vacía ante faltantes (sin imputar ceros artificiales que distorsionen promedios). Los valores textuales faltantes se estandarizan como `"unknown"` y se descartan registros sin `forecast_date`.
- **Seguridad:** Toda configuración y credencial opcional (`API_KEY`) se carga mediante `python-dotenv` desde `.env`, excluido del repositorio vía `.gitignore`.
- **Resiliencia:** El script captura errores HTTP (`4xx`/`5xx` con `raise_for_status()`), `Timeout`, `ConnectionError`, JSON malformado y respuestas con esquema incompleto, informando el fallo por log sin colapsar con trazas no controladas.

## Instalación y Ejecución

1. Clonar el repositorio:
```bash
git clone https://github.com/villegasivaniv-creator/weather-api-extractor.git
cd weather-api-extractor
```

2. Crear y activar entorno virtual:
```bash
py -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate
```

3. Instalar dependencias:
```bash
pip install -r requirements.txt
```

4. Configurar variables de entorno:
```bash
# Windows PowerShell / CMD:
copy .env.example .env
# Linux / macOS:
cp .env.example .env
```

5. Ejecutar el script:
```bash
py extract_data.py
```
