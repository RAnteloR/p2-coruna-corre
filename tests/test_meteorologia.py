"""Tests unitarios para src/meteorologia.py (sin peticiones reales a internet)."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from src.meteorologia import (
    COLUMNAS_METEO,
    construir_meteo_csv,
    construir_url_open_meteo,
    integrar_meteo_en_carreiras,
    parsear_datos_meteo,
)


def _json_ejemplo() -> bytes:
    """Devuelve un JSON de Open-Meteo simulado (diario + horario) en bytes."""
    datos = {
        "daily": {
            "time": ["2026-03-14", "2026-03-15", "2026-04-12"],
            "temperature_2m_mean": [10.9, 11.5, 9.6],
            "temperature_2m_max": [12.8, 14.0, 13.4],
            "precipitation_sum": [8.3, 0.0, 2.3],
        },
        "hourly": {
            "time": [
                "2026-03-14T10:00",
                "2026-03-14T20:00",
                "2026-04-12T10:00",
            ],
            "temperature_2m": [10.2, 11.0, 9.8],
            "precipitation": [1.4, 0.0, 0.2],
        },
    }
    return json.dumps(datos).encode("utf-8")


def test_construir_url_open_meteo():
    url = construir_url_open_meteo("2026-03-14", "2026-10-25")
    assert "archive-api.open-meteo.com/v1/archive" in url
    assert "start_date=2026-03-14" in url
    assert "end_date=2026-10-25" in url
    assert "temperature_2m_mean,temperature_2m_max,precipitation_sum" in url
    assert "hourly=temperature_2m,precipitation" in url


def test_parsear_datos_meteo_filtra_y_ordena():
    horas = {"2026-03-14": "20:00", "2026-04-12": "10:00"}
    tabla = parsear_datos_meteo(
        _json_ejemplo(),
        ["2026-04-12", "2026-03-14"],
        horas_por_fecha=horas,
    )

    assert list(tabla.columns) == COLUMNAS_METEO
    assert list(tabla["fecha"]) == ["2026-03-14", "2026-04-12"]
    assert tabla.loc[0, "temp_media"] == 10.9
    assert tabla.loc[0, "temp_salida"] == 11.0
    assert tabla.loc[0, "precip_salida_mm"] == 0.0
    assert tabla.loc[1, "precip_mm"] == 2.3
    assert tabla.loc[1, "precip_salida_mm"] == 0.2


def test_parsear_datos_meteo_falla_si_falta_fecha():
    with pytest.raises(ValueError, match="Faltan datos meteorologicos"):
        parsear_datos_meteo(_json_ejemplo(), ["2026-03-14", "2026-09-13"])


def test_construir_meteo_csv_desde_cache(tmp_path):
    ruta_distancias = tmp_path / "distancias.csv"
    ruta_cache = tmp_path / "cache_meteo.json"
    ruta_salida = tmp_path / "meteo.csv"

    pd.DataFrame(
        {
            "carrera_id": ["carrera_01", "carrera_02"],
            "fecha": ["2026-03-14", "2026-04-12"],
            "salida": ["20:00", "10:00"],
        }
    ).to_csv(ruta_distancias, index=False)
    ruta_cache.write_bytes(_json_ejemplo())

    tabla = construir_meteo_csv(
        ruta_distancias=ruta_distancias,
        ruta_salida=ruta_salida,
        ruta_cache=ruta_cache,
    )

    assert ruta_salida.exists()
    assert len(tabla) == 2
    assert list(tabla.columns) == COLUMNAS_METEO
    assert tabla.loc[0, "temp_salida"] == 11.0


def test_integrar_meteo_en_carreiras_conserva_filas():
    carreiras = pd.DataFrame(
        {
            "carrera_id": ["carrera_01", "carrera_02"],
            "orden": [1, 2],
            "fecha": ["2026-03-14", "2026-04-12"],
            "distancia_km": [6.625, 6.7],
            "n_participantes": [1489, 929],
        }
    )
    meteo = parsear_datos_meteo(
        _json_ejemplo(),
        ["2026-03-14", "2026-04-12"],
        horas_por_fecha={"2026-03-14": "20:00", "2026-04-12": "10:00"},
    )

    unida = integrar_meteo_en_carreiras(carreiras, meteo)

    assert len(unida) == 2
    assert unida.loc[0, "temp_max"] == 12.8
    assert unida.loc[0, "precip_salida_mm"] == 0.0
    assert unida.loc[1, "precip_mm"] == 2.3


def test_integrar_meteo_no_duplica_columnas_si_se_repite():
    carreiras = pd.DataFrame(
        {
            "carrera_id": ["carrera_01"],
            "orden": [1],
            "fecha": ["2026-03-14"],
            "distancia_km": [6.625],
            "n_participantes": [1489],
        }
    )
    meteo = parsear_datos_meteo(
        _json_ejemplo(),
        ["2026-03-14"],
        horas_por_fecha={"2026-03-14": "20:00"},
    )

    primera = integrar_meteo_en_carreiras(carreiras, meteo)
    segunda = integrar_meteo_en_carreiras(primera, meteo)

    assert list(primera.columns) == list(segunda.columns)
    assert len(segunda) == 1