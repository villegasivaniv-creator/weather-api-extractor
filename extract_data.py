import csv
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

CSV_COLUMNS = [
    "forecast_date",
    "location",
    "temp_max_c",
    "temp_min_c",
    "thermal_amplitude_c",
    "precipitation_mm",
    "wind_max_kmh",
    "extracted_at_utc",
]


def load_config() -> dict[str, Any]:
    load_dotenv()

    base_url = os.getenv("API_BASE_URL")
    if not base_url:
        raise EnvironmentError(
            "Falta API_BASE_URL en el entorno. Copiá .env.example a .env y verificá los valores."
        )

    return {
        "base_url": base_url.strip(),
        "api_key": os.getenv("API_KEY", "").strip(),
        "latitude": float(os.getenv("LATITUDE", "-32.8895")),
        "longitude": float(os.getenv("LONGITUDE", "-68.8458")),
        "location_name": os.getenv("LOCATION_NAME", "unknown").strip() or "unknown",
        "timezone": os.getenv("TIMEZONE", "UTC").strip(),
        "forecast_days": int(os.getenv("FORECAST_DAYS", "7")),
        "timeout": int(os.getenv("REQUEST_TIMEOUT", "15")),
        "output_file": Path(os.getenv("OUTPUT_FILE", "data_extracted.csv")),
    }


def fetch_weather_data(config: dict[str, Any]) -> dict[str, Any]:
    params: dict[str, Any] = {
        "latitude": config["latitude"],
        "longitude": config["longitude"],
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max",
        "timezone": config["timezone"],
        "forecast_days": config["forecast_days"],
    }
    headers = {"Accept": "application/json"}

    if config["api_key"]:
        headers["Authorization"] = f"Bearer {config['api_key']}"

    logger.info(
        "Consultando API en %s para %s...",
        config["base_url"],
        config["location_name"],
    )

    try:
        response = requests.get(
            config["base_url"],
            params=params,
            headers=headers,
            timeout=config["timeout"],
        )
        response.raise_for_status()
        payload = response.json()

    except requests.exceptions.HTTPError as err:
        status_code = err.response.status_code if err.response is not None else "N/A"
        logger.error("Error HTTP %s recibido desde la API: %s", status_code, err)
        sys.exit(1)
    except requests.exceptions.Timeout:
        logger.error(
            "Timeout agotado (%ss) esperando respuesta de la API.",
            config["timeout"],
        )
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        logger.error("Error de conexión: no se pudo alcanzar el servidor de la API.")
        sys.exit(1)
    except requests.exceptions.RequestException as err:
        logger.error("Error general en la solicitud HTTP: %s", err)
        sys.exit(1)
    except ValueError:
        logger.error("La respuesta recibida no pudo parsearse como JSON válido.")
        sys.exit(1)

    if "daily" not in payload or not payload["daily"].get("time"):
        logger.error("Estructura inesperada: la respuesta no contiene el bloque 'daily'.")
        sys.exit(1)

    logger.info("Extracción exitosa (HTTP %d).", response.status_code)
    return payload


def transform_weather_data(
    payload: dict[str, Any], config: dict[str, Any]
) -> list[dict[str, Any]]:
    daily = payload["daily"]
    dates = daily.get("time", [])
    temp_max = daily.get("temperature_2m_max", [])
    temp_min = daily.get("temperature_2m_min", [])
    precip = daily.get("precipitation_sum", [])
    wind_max = daily.get("wind_speed_10m_max", [])

    extracted_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    records: list[dict[str, Any]] = []
    null_count = 0

    for idx, date_str in enumerate(dates):
        if not date_str:
            continue

        t_max = temp_max[idx] if idx < len(temp_max) else None
        t_min = temp_min[idx] if idx < len(temp_min) else None
        p_sum = precip[idx] if idx < len(precip) else None
        w_max = wind_max[idx] if idx < len(wind_max) else None

        thermal_amp = (
            round(float(t_max) - float(t_min), 2)
            if t_max is not None and t_min is not None
            else None
        )

        row = {
            "forecast_date": str(date_str),
            "location": config["location_name"] or "unknown",
            "temp_max_c": round(float(t_max), 2) if t_max is not None else "",
            "temp_min_c": round(float(t_min), 2) if t_min is not None else "",
            "thermal_amplitude_c": thermal_amp if thermal_amp is not None else "",
            "precipitation_mm": round(float(p_sum), 2) if p_sum is not None else "",
            "wind_max_kmh": round(float(w_max), 2) if w_max is not None else "",
            "extracted_at_utc": extracted_at,
        }
        null_count += sum(1 for val in row.values() if val == "")
        records.append(row)

    logger.info(
        "Transformación completada: %d filas generadas | %d celdas nulas detectadas.",
        len(records),
        null_count,
    )
    return records


def save_dataset(records: list[dict[str, Any]], output_file: Path) -> None:
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with output_file.open(mode="w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(records)
    logger.info("Archivo guardado correctamente en: %s", output_file)


def main() -> None:
    try:
        config = load_config()
        raw_payload = fetch_weather_data(config)
        clean_records = transform_weather_data(raw_payload, config)
        save_dataset(clean_records, config["output_file"])
    except (EnvironmentError, ValueError) as err:
        logger.critical("Error de configuración o parámetros: %s", err)
        sys.exit(1)


if __name__ == "__main__":
    main()
