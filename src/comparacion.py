"""Comparación de dos ediciones del circuito (issue #11, opcional O3).

Pasos:
1. cargar_edicion(): lee las tablas de interim/ de una edición, las limpia con
   src.limpieza.limpiar_carrera (las mismas funciones de B) y les pone un código pseudónimo.
2. Entre ediciones el dorsal NO sirve (cada año se reparten otros), así que la clave de persona
   es siempre el nombre normalizado, con el mismo HMAC y la misma CHAVE que en la ligazón
   normal (src.ligazon). Se reutiliza src.integracion.asignar_codigos con dorsal_fiable=False.
3. Las tres comparaciones: participacion_por_grupo(), repetidores() y evolucion_tiempos().

Las funciones devuelven solo recuentos y estadísticos: nunca nombres ni dorsales. Las tablas con
código pseudónimo no llevan ni nombre, ni apellidos, ni dorsal.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.config import DIR_INTERIM
from src.integracion import asignar_codigos
from src.limpieza import limpiar_carrera

COLUMNAS_COMPARACION = [
    "edicion", "codigo_persona", "ligable", "carrera_id", "orden", "sexo", "categoria",
    "tempo_s", "tempo_marca",
]


def cargar_edicion(
    edicion: int,
    prefijo: str = "",
    distancias: dict | None = None,
    llave: bytes | None = None,
    dir_interim: Path = DIR_INTERIM,
    max_orden: int | None = None,
) -> pd.DataFrame:
    """Limpia y pseudonimiza todas las carreras de una edición. Devuelve una fila por participación.

    - prefijo: el de los ficheros de interim/ ("" para la actual, "ed2025_" para la de 2025).
    - distancias: {carrera_id: metros} para marcar los tiempos imposibles; si falta, se usa el
      mínimo general de 12 minutos (en la edición anterior no se conocen las distancias).
    - max_orden: se ignoran las carreras con orden mayor (para comparar solo las comunes).
    """
    distancias = distancias or {}
    limpias = []
    for ruta in sorted(dir_interim.glob(f"{prefijo}carrera_??.csv")):
        carrera_id = ruta.stem
        orden = int(carrera_id.split("_")[-1])
        if max_orden is not None and orden > max_orden:
            continue
        crudo = pd.read_csv(ruta, dtype=str, keep_default_na=False)
        limpias.append(limpiar_carrera(crudo, carrera_id, distancias.get(carrera_id)))
    if not limpias:
        raise FileNotFoundError(f"No hay carreras con prefijo «{prefijo}» en {dir_interim}")
    tabla = pd.concat(limpias, ignore_index=True)
    tabla["dorsal"] = tabla["dorsal"].astype(str)
    tabla["inscrito_circuito"] = False  # entre ediciones no hay lista de inscritos comparable
    tabla = asignar_codigos(tabla, dorsal_fiable=False, llave=llave)
    tabla["edicion"] = edicion
    return tabla


def medir_dorsal_entre_ediciones(a: pd.DataFrame, b: pd.DataFrame) -> dict:
    """Mide si el dorsal sirve para reconocer a alguien de una edición a la siguiente.

    Devuelve solo recuentos: de las personas (por nombre) que aparecen en las dos ediciones,
    cuántas conservan el dorsal. Se usa para justificar que la clave es el nombre y no el dorsal.
    """
    def por_codigo(t):
        t = t[t["ligable"]]
        return t.groupby("codigo_persona")["dorsal"].agg(lambda s: set(s))

    da, db = por_codigo(a), por_codigo(b)
    comunes = da.index.intersection(db.index)
    mismo = sum(bool(da[c] & db[c]) for c in comunes)
    return {"personas_en_ambas": int(len(comunes)), "con_algun_dorsal_igual": int(mismo)}


def anonimizar(tabla: pd.DataFrame) -> pd.DataFrame:
    """Quita nombre, apellidos y dorsal: lo único que sale de aquí es el código pseudónimo."""
    return tabla[COLUMNAS_COMPARACION].copy()


# --------------------------------------------------------------------------------------
# 1. Participación por sexo y categoría
# --------------------------------------------------------------------------------------

def participacion_por_grupo(ediciones: pd.DataFrame, columna: str) -> pd.DataFrame:
    """Participaciones y personas distintas por edición y grupo (`sexo` o `categoria`).

    Devuelve una tabla con una fila por grupo y, para cada edición, las participaciones, las
    personas distintas y el porcentaje de participaciones sobre el total de esa edición.
    """
    base = ediciones.assign(**{columna: ediciones[columna].fillna("SIN_DATO")})
    resumen = (
        base.groupby(["edicion", columna])
        .agg(participaciones=("codigo_persona", "size"), personas=("codigo_persona", "nunique"))
        .reset_index()
    )
    resumen["pct_participaciones"] = (
        100 * resumen["participaciones"] / resumen.groupby("edicion")["participaciones"].transform("sum")
    ).round(1)
    return resumen.pivot(index=columna, columns="edicion").fillna(0)


# --------------------------------------------------------------------------------------
# 2. Personas que repiten
# --------------------------------------------------------------------------------------

def repetidores(anterior: pd.DataFrame, actual: pd.DataFrame) -> dict:
    """Cuántas personas corren en las dos ediciones. Solo cuenta personas ligables.

    Una persona «no ligable» (su nombre sale dos veces en la misma carrera, así que son
    personas distintas) no se une con nada y se deja fuera del cálculo.
    """
    pa = set(anterior.loc[anterior["ligable"], "codigo_persona"])
    pb = set(actual.loc[actual["ligable"], "codigo_persona"])
    ambas = pa & pb
    return {
        "personas_anterior": len(pa),
        "personas_actual": len(pb),
        "repiten": len(ambas),
        "pct_de_anterior_que_vuelve": round(100 * len(ambas) / len(pa), 1),
        "pct_de_actual_que_ya_corrio": round(100 * len(ambas) / len(pb), 1),
        "nuevas_en_actual": len(pb - pa),
        "no_vuelven": len(pa - pb),
    }


def repetidores_por_grupo(anterior: pd.DataFrame, actual: pd.DataFrame, columna: str) -> pd.DataFrame:
    """% de las personas de la edición anterior que vuelven en la actual, por `sexo` o `categoria`.

    El grupo es el de la edición anterior (la categoría puede cambiar de un año a otro).
    """
    a = anterior[anterior["ligable"]].drop_duplicates("codigo_persona")
    vuelven = set(actual.loc[actual["ligable"], "codigo_persona"])
    a = a.assign(vuelve=a["codigo_persona"].isin(vuelven), grupo=a[columna].fillna("SIN_DATO"))
    tabla = a.groupby("grupo").agg(personas=("vuelve", "size"), vuelven=("vuelve", "sum"))
    tabla["pct_vuelven"] = (100 * tabla["vuelven"] / tabla["personas"]).round(1)
    return tabla


def veces_que_corre(ediciones: pd.DataFrame) -> pd.DataFrame:
    """Número de carreras que corre cada persona ligable en cada edición (distribución)."""
    t = ediciones[ediciones["ligable"]]
    por_persona = t.groupby(["edicion", "codigo_persona"]).size().rename("carreras").reset_index()
    return por_persona.groupby(["edicion", "carreras"]).size().unstack(0).fillna(0).astype(int)


# --------------------------------------------------------------------------------------
# 3. Evolución de los tiempos
# --------------------------------------------------------------------------------------

def tiempos_validos(tabla: pd.DataFrame) -> pd.DataFrame:
    """Filas con tiempo `ok` (sin faltantes ni imposibles) y tiempo en segundos como entero."""
    t = tabla[(tabla["tempo_marca"] == "ok") & tabla["tempo_s"].notna()].copy()
    t["tempo_s"] = t["tempo_s"].astype(int)
    return t


def mediana_por_carrera(ediciones: pd.DataFrame) -> pd.DataFrame:
    """Mediana del tiempo (minutos) de cada carrera (por orden) y edición, con la participación."""
    t = tiempos_validos(ediciones)
    res = t.groupby(["orden", "edicion"])["tempo_s"].agg(["median", "size"]).reset_index()
    res["mediana_min"] = (res["median"] / 60).round(2)
    return res.pivot(index="orden", columns="edicion", values=["mediana_min", "size"])


def evolucion_tiempos(anterior: pd.DataFrame, actual: pd.DataFrame) -> pd.DataFrame:
    """Para quien corre la misma carrera (mismo orden) en las dos ediciones, la diferencia de tiempo.

    Devuelve una fila por persona y carrera con `tempo_anterior`, `tempo_actual` y `diferencia_s`
    (negativa = mejora). Solo con tiempos válidos en las dos y solo personas ligables.
    """
    cols = ["codigo_persona", "orden", "sexo", "tempo_s"]
    a = tiempos_validos(anterior[anterior["ligable"]])[cols].rename(columns={"tempo_s": "tempo_anterior", "sexo": "sexo_anterior"})
    b = tiempos_validos(actual[actual["ligable"]])[cols].rename(columns={"tempo_s": "tempo_actual"})
    pares = a.merge(b, on=["codigo_persona", "orden"], how="inner", validate="one_to_one")
    pares["diferencia_s"] = pares["tempo_actual"] - pares["tempo_anterior"]
    return pares


def resumen_evolucion(pares: pd.DataFrame) -> pd.DataFrame:
    """Por carrera: nº de pares, mediana de la diferencia (s) y % que mejora el tiempo."""
    return pares.groupby("orden").agg(
        pares=("diferencia_s", "size"),
        mediana_diferencia_s=("diferencia_s", "median"),
        pct_mejoran=("diferencia_s", lambda d: round(100 * (d < 0).mean(), 1)),
    )


def cociente_tiempos(pares: pd.DataFrame) -> pd.DataFrame:
    """Por carrera: cociente tiempo actual / tiempo anterior de la misma persona (p25, mediana, p75).

    Sirve para detectar un cambio de recorrido: si la distancia cambia, a casi todo el mundo se
    le multiplica el tiempo por el mismo factor (cociente alto y con poca dispersión); si solo
    hay variación normal, el cociente queda en torno a 1.
    """
    cociente = pares["tempo_actual"] / pares["tempo_anterior"]
    tabla = cociente.groupby(pares["orden"]).quantile([0.25, 0.5, 0.75]).unstack()
    tabla.columns = ["cociente_p25", "cociente_mediano", "cociente_p75"]
    return tabla.round(3)
