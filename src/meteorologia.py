"""Descarga e integracion de datos meteorologicos para el circuito (Issue #14, O1).

Fuente abierta: API historica de Open-Meteo (https://archive-api.open-meteo.com/v1/archive),
datos de reanalisis meteorologico bajo licencia CC BY 4.0 para las coordenadas de A Coruna
(43.3713, -8.3960). No corresponde a una estacion fisica concreta.

Pasos:
1. descargar_datos_meteo(): descarga el JSON diario y horario con src.obtencion.descargar().
2. parsear_datos_meteo(): extrae temperatura media, maxima, lluvia diaria y datos a la hora de salida.
3. construir_meteo_csv(): genera datos/externos/meteo.csv con las fechas de distancias.csv.
4. integrar_meteo_en_carreiras(): anade las columnas meteorologicas a carreiras.csv sin perder filas.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.config import DIR_EXTERNOS, DIR_RAW, RAIZ
from src.obtencion import descargar

# Coordenadas de A Coruna (zona centro / paseo maritimo)
LATITUD_CORUNA = 43.3713
LONGITUD_CORUNA = -8.3960
ZONA_HORARIA = "Europe/Madrid"
HORA_SALIDA_DEFECTO = "10:00"

URL_BASE_OPEN_METEO = "https://archive-api.open-meteo.com/v1/archive"
COLUMNAS_METEO_BASE = ["fecha", "temp_media", "temp_max", "precip_mm"]
COLUMNAS_METEO = [
    "fecha",
    "temp_media",
    "temp_max",
    "precip_mm",
    "temp_salida",
    "precip_salida_mm",
]

RUTA_DISTANCIAS = DIR_EXTERNOS / "distancias.csv"
RUTA_METEO_CSV = DIR_EXTERNOS / "meteo.csv"
RUTA_CACHE_METEO = DIR_RAW / "meteo" / "open_meteo_coruna.json"


def construir_url_open_meteo(fecha_inicio: str, fecha_fin: str) -> str:
    """Construye la URL de la API historica de Open-Meteo (datos diarios y horarios)."""
    return (
        f"{URL_BASE_OPEN_METEO}"
        f"?latitude={LATITUD_CORUNA}&longitude={LONGITUD_CORUNA}"
        f"&start_date={fecha_inicio}&end_date={fecha_fin}"
        f"&daily=temperature_2m_mean,temperature_2m_max,precipitation_sum"
        f"&hourly=temperature_2m,precipitation"
        f"&timezone={ZONA_HORARIA}"
    )


def descargar_datos_meteo(
    fecha_inicio: str,
    fecha_fin: str,
    destino: Path = RUTA_CACHE_METEO,
    forzar: bool = False,
) -> bytes:
    """Descarga el JSON de Open-Meteo usando la funcion comun descargar()."""
    url = construir_url_open_meteo(fecha_inicio, fecha_fin)
    return descargar(url, destino=destino, forzar=forzar)


def parsear_datos_meteo(
    contenido_json: bytes,
    fechas_objetivo: list[str],
    horas_por_fecha: dict[str, str] | None = None,
) -> pd.DataFrame:
    """Convierte el JSON de Open-Meteo en un DataFrame con solo las fechas pedidas."""
    datos = json.loads(contenido_json.decode("utf-8"))
    diario = datos["daily"]

    tabla_completa = pd.DataFrame(
        {
            "fecha": diario["time"],
            "temp_media": diario["temperature_2m_mean"],
            "temp_max": diario["temperature_2m_max"],
            "precip_mm": diario["precipitation_sum"],
        }
    )

    fechas_ordenadas = sorted(set(fechas_objetivo))
    tabla_filtrada = tabla_completa[tabla_completa["fecha"].isin(fechas_ordenadas)].copy()
    tabla_filtrada = tabla_filtrada.sort_values("fecha").reset_index(drop=True)

    faltantes = set(fechas_ordenadas) - set(tabla_filtrada["fecha"])
    if faltantes:
        raise ValueError(f"Faltan datos meteorologicos para las fechas: {sorted(faltantes)}")

    # Si el JSON incluye datos por horas, sacamos la temperatura y lluvia a la hora de salida
    if "hourly" in datos:
        horario = datos["hourly"]
        indice_horas = {marca: pos for pos, marca in enumerate(horario["time"])}
        horas = horas_por_fecha or {}
        temps_salida = []
        precips_salida = []

        for fecha in tabla_filtrada["fecha"]:
            hora = horas.get(fecha, HORA_SALIDA_DEFECTO)
            marca_horaria = f"{fecha}T{hora}"
            if marca_horaria not in indice_horas:
                raise ValueError(f"Faltan datos horarios para {marca_horaria}")
            pos = indice_horas[marca_horaria]
            temps_salida.append(horario["temperature_2m"][pos])
            precips_salida.append(horario["precipitation"][pos])

        tabla_filtrada["temp_salida"] = temps_salida
        tabla_filtrada["precip_salida_mm"] = precips_salida
        return tabla_filtrada[COLUMNAS_METEO]

    return tabla_filtrada[COLUMNAS_METEO_BASE]


def construir_meteo_csv(
    ruta_distancias: Path = RUTA_DISTANCIAS,
    ruta_salida: Path = RUTA_METEO_CSV,
    ruta_cache: Path = RUTA_CACHE_METEO,
    forzar: bool = False,
) -> pd.DataFrame:
    """Lee las fechas de distancias.csv, descarga la meteorologia y guarda datos/externos/meteo.csv."""
    distancias = pd.read_csv(ruta_distancias, dtype=str).fillna("")
    fechas = sorted(f for f in distancias["fecha"].str.strip().unique().tolist() if f)
    if not fechas:
        raise ValueError("No se encontraron fechas validas en distancias.csv")

    # Asociamos cada fecha con su hora de salida (si falta, usamos 10:00 por defecto)
    horas_por_fecha = {}
    for fila in distancias.itertuples(index=False):
        fecha = fila.fecha.strip()
        hora = getattr(fila, "salida", "").strip() if hasattr(fila, "salida") else ""
        if fecha:
            horas_por_fecha[fecha] = hora or HORA_SALIDA_DEFECTO

    contenido = descargar_datos_meteo(
        fecha_inicio=fechas[0],
        fecha_fin=fechas[-1],
        destino=ruta_cache,
        forzar=forzar,
    )
    tabla_meteo = parsear_datos_meteo(contenido, fechas, horas_por_fecha=horas_por_fecha)

    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    tabla_meteo.to_csv(ruta_salida, index=False, encoding="utf-8")
    return tabla_meteo


def integrar_meteo_en_carreiras(
    tabla_carreiras: pd.DataFrame,
    tabla_meteo: pd.DataFrame,
) -> pd.DataFrame:
    """Une las columnas meteorologicas a carreiras.csv por fecha sin perder ni duplicar filas."""
    columnas_disponibles = [c for c in COLUMNAS_METEO if c in tabla_meteo.columns]
    columnas_datos = [c for c in columnas_disponibles if c != "fecha"]

    # Si ya se habia integrado antes, quitamos esas columnas para no duplicarlas
    columnas_a_quitar = [c for c in columnas_datos if c in tabla_carreiras.columns]
    base = tabla_carreiras.drop(columns=columnas_a_quitar).copy()
    meteo = tabla_meteo[columnas_disponibles].copy()

    base["fecha"] = base["fecha"].astype(str).str.strip()
    meteo["fecha"] = meteo["fecha"].astype(str).str.strip()

    unida = base.merge(meteo, on="fecha", how="left", validate="many_to_one")
    assert len(unida) == len(tabla_carreiras), "La integracion meteorologica cambio el numero de filas"
    return unida


if __name__ == "__main__":
    tabla = construir_meteo_csv()
    print(f"Meteorologia guardada en: {RUTA_METEO_CSV.relative_to(RAIZ)}")
    print(tabla.to_string(index=False))