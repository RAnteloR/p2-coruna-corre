"""Integración de las carreras y ligazón de personas (issue #10, Hito 2).

Pasos:
1. unir_carreras(): junta las tablas limpias de cada carrera y marca inscrito_circuito.
2. medir_dorsales() / decidir_dorsal_fiable(): comprueba si el dorsal identifica siempre a la
   misma persona entre las carreras de quien NO está inscrito en el circuito.
3. asignar_codigos(): calcula la clave de persona y su código pseudónimo (HMAC).
4. contar_casos_dudosos(): cuenta los posibles errores de la ligazón sin mostrar a nadie.
5. tabla_participaciones() / tabla_carreiras(): las dos tablas finales, sin nombres ni dorsales.

Ninguna función imprime ni devuelve nombres o dorsales en sus resúmenes: solo recuentos.
"""

from __future__ import annotations

import pandas as pd

from src.cruce import clasificar_cruce
from src.ligazon import clave_persona, codigo_hmac, nombre_completo, normalizar_nombre
from src.meteorologia import RUTA_METEO_CSV, integrar_meteo_en_carreiras

COLUMNAS_PARTICIPACIONES = [
    "codigo_persona", "carrera_id", "orden", "sexo", "categoria", "posto", "posto_sexo",
    "posto_categoria", "tempo_s", "tempo_marca", "inscrito_circuito",
]

COLUMNAS_CARREIRAS = [
    "carrera_id", "orden", "fecha", "distancia_km", "n_participantes",
    "temp_media", "temp_max", "precip_mm", "temp_salida", "precip_salida_mm",
]

COLUMNAS_PROHIBIDAS = {"nome", "apelidos", "dorsal", "nombre", "apellidos", "nome_completo"}


def unir_carreras(tablas: list[pd.DataFrame], tabla_inscritos: pd.DataFrame) -> pd.DataFrame:
    """Une las tablas limpias de las carreras y marca cuáles son de inscritos en el circuito.

    Añade `inscrito_circuito` (True/False) y `tipo_cruce` (cómo se cruzó con la lista de inscritos).
    También añade `dorsal_circuito`: el dorsal que identifica a la persona en el circuito. Es el de
    la carrera salvo en los inscritos cruzados solo por nombre (`solo_nombre`): su dorsal de esa
    carrera no coincide con el de la lista, y se usa el de la lista para que sigan siendo la misma
    persona en todas las carreras.
    Comprueba que no se pierde ni se duplica ninguna fila.
    """
    marcadas = [clasificar_cruce(t, tabla_inscritos) for t in tablas]
    unida = pd.concat(marcadas, ignore_index=True)
    assert len(unida) == sum(len(t) for t in tablas), "La unión cambió el número de filas"

    unida["dorsal_circuito"] = unida["dorsal"]
    por_nombre = unida["tipo_cruce"] == "solo_nombre"
    if por_nombre.any():
        dorsal_lista = _dorsal_por_nombre(tabla_inscritos)
        unida.loc[por_nombre, "dorsal_circuito"] = (
            _nombre_normalizado(unida)[por_nombre].map(dorsal_lista).fillna(unida.loc[por_nombre, "dorsal"])
        )
    return unida


def _dorsal_por_nombre(tabla_inscritos: pd.DataFrame) -> dict:
    """Dorsal de la lista de inscritos de cada nombre normalizado. Los nombres repetidos se omiten."""
    nombres = _nombre_normalizado(tabla_inscritos)
    dorsales = tabla_inscritos["dorsal"].astype(str).str.strip()
    unicos = ~nombres.duplicated(keep=False)
    return dict(zip(nombres[unicos], dorsales[unicos]))


def _nombre_normalizado(tabla: pd.DataFrame) -> pd.Series:
    """Nombre completo normalizado de cada fila (solo para calcular, nunca para mostrar)."""
    return pd.Series(
        [normalizar_nombre(nombre_completo(n, a)) for n, a in zip(tabla["nome"], tabla["apelidos"])],
        index=tabla.index,
    )


def medir_dorsales(tabla: pd.DataFrame) -> dict:
    """Mide si el dorsal identifica a la misma persona entre carreras, para quien NO es inscrito.

    Devuelve solo recuentos:
    - nombres_en_varias_carreras: nombres (normalizados) que aparecen en 2 o más carreras.
    - nombres_con_varios_dorsales: de esos, los que cambian de dorsal entre carreras.
    - dorsales_en_varias_carreras: dorsales que aparecen en 2 o más carreras.
    - dorsales_con_varios_nombres: de esos, los que corresponden a más de un nombre.
    """
    sin_inscribir = tabla.loc[~tabla["inscrito_circuito"]].copy()
    sin_inscribir["_nombre"] = _nombre_normalizado(sin_inscribir)

    por_nombre = sin_inscribir.groupby("_nombre").agg(
        carreras=("carrera_id", "nunique"), dorsales=("dorsal", "nunique")
    )
    por_dorsal = sin_inscribir.groupby("dorsal").agg(
        carreras=("carrera_id", "nunique"), nombres=("_nombre", "nunique")
    )
    repetidos = por_nombre[por_nombre["carreras"] >= 2]
    dorsales_repetidos = por_dorsal[por_dorsal["carreras"] >= 2]
    return {
        "filas_sin_inscribir": int(len(sin_inscribir)),
        "nombres_en_varias_carreras": int(len(repetidos)),
        "nombres_con_varios_dorsales": int((repetidos["dorsales"] > 1).sum()),
        "dorsales_en_varias_carreras": int(len(dorsales_repetidos)),
        "dorsales_con_varios_nombres": int((dorsales_repetidos["nombres"] > 1).sum()),
    }


def decidir_dorsal_fiable(medidas: dict, umbral: float = 0.01) -> bool:
    """Decide si el dorsal es fiable para quien no está inscrito.

    Es fiable solo si casi nunca se contradice: como mucho `umbral` (1 %) de los nombres repetidos
    cambia de dorsal y de los dorsales repetidos cambia de nombre. Si no hay repetidos, no hay
    evidencia y se considera no fiable (se usa el nombre).
    """
    if medidas["nombres_en_varias_carreras"] == 0 or medidas["dorsales_en_varias_carreras"] == 0:
        return False
    fallos_nombre = medidas["nombres_con_varios_dorsales"] / medidas["nombres_en_varias_carreras"]
    fallos_dorsal = medidas["dorsales_con_varios_nombres"] / medidas["dorsales_en_varias_carreras"]
    return fallos_nombre <= umbral and fallos_dorsal <= umbral


def asignar_codigos(
    tabla: pd.DataFrame, dorsal_fiable: bool, llave: bytes | None = None
) -> pd.DataFrame:
    """Añade `codigo_persona` (HMAC de la clave de persona) a cada fila.

    La clave sigue la figura 4: inscrito -> dorsal; no inscrito -> dorsal si es fiable, si no
    el nombre normalizado. `llave` es la clave secreta; si no se da, se lee de .env.

    Si una misma clave sale más de una vez en la misma carrera, son personas distintas con
    seguridad (nadie corre dos veces la misma prueba). No se pueden seguir entre carreras, así
    que cada una recibe un código propio, ligado a esa carrera y a su dorsal, y se marca
    `ligable = False`.
    """
    resultado = tabla.copy()
    columna_dorsal = "dorsal_circuito" if "dorsal_circuito" in tabla.columns else "dorsal"
    claves = pd.Series(
        [
            clave_persona(nombre_completo(f["nome"], f["apelidos"]), f[columna_dorsal],
                          bool(f["inscrito_circuito"]), dorsal_fiable)
            for _, f in tabla.iterrows()
        ],
        index=tabla.index,
    )
    repetida = pd.DataFrame({"clave": claves, "carrera": tabla["carrera_id"]}).duplicated(keep=False)
    claves = claves.where(~repetida, claves + "|" + tabla["carrera_id"] + "|" + tabla["dorsal"].astype(str))

    resultado["codigo_persona"] = [codigo_hmac(c, llave) for c in claves]
    resultado["ligable"] = ~repetida
    assert len(resultado) == len(tabla)
    return resultado


def contar_casos_dudosos(tabla: pd.DataFrame) -> dict:
    """Cuenta los casos dudosos de la ligazón. Solo recuentos, nunca personas.

    Requiere `codigo_persona` (ver asignar_codigos).
    - filas_no_ligadas: filas cuya clave se repetía dentro de una misma carrera (FALSOS POSITIVOS
      seguros: dos personas tomadas como una, por ejemplo homónimos o un nombre genérico).
      Se separan en asignar_codigos() y no se pueden seguir entre carreras.
    - mismo_codigo_en_una_carrera: comprobación; tras asignar_codigos() debe ser 0.
    - conjuntos_de_palabras_con_varios_codigos: conjuntos de palabras (sin importar el orden) que
      aparecen con más de un código, por ejemplo "Eva Ruiz" y "Ruiz Eva". Son posibles FALSOS
      NEGATIVOS (la misma persona tomada como dos).
    - tipo_cruce: recuento de cómo se cruzó cada fila con la lista de inscritos.
    """
    repetidas = tabla.duplicated(subset=["codigo_persona", "carrera_id"], keep=False)

    nombres = _nombre_normalizado(tabla)
    palabras = nombres.map(lambda n: " ".join(sorted(n.split())))
    por_conjunto = pd.DataFrame({"conjunto": palabras, "codigo": tabla["codigo_persona"]})
    por_conjunto = por_conjunto.drop_duplicates()
    # Un mismo conjunto de palabras con varios códigos: puede ser la misma persona escrita distinto
    # (o dos personas que de verdad se llaman igual; no se puede saber).
    otros_ordenes = por_conjunto.groupby("conjunto")["codigo"].nunique()

    return {
        "participaciones": int(len(tabla)),
        "personas_distintas": int(tabla["codigo_persona"].nunique()),
        "filas_no_ligadas": int((~tabla["ligable"]).sum()) if "ligable" in tabla.columns else 0,
        "mismo_codigo_en_una_carrera": int(repetidas.sum()),
        "conjuntos_de_palabras_con_varios_codigos": int((otros_ordenes > 1).sum()),
        "tipo_cruce": {k: int(v) for k, v in tabla["tipo_cruce"].value_counts().items()},
    }


def tabla_participaciones(tabla: pd.DataFrame) -> pd.DataFrame:
    """Devuelve `participaciones.csv`: una fila por persona y carrera, sin nombres ni dorsales."""
    final = tabla[COLUMNAS_PARTICIPACIONES].copy()
    for columna in ["orden", "posto", "posto_sexo", "posto_categoria", "tempo_s"]:
        final[columna] = pd.to_numeric(final[columna], errors="coerce").astype("Int64")
    final["inscrito_circuito"] = final["inscrito_circuito"].astype(bool)
    assert not (set(final.columns) & COLUMNAS_PROHIBIDAS), "La tabla final lleva datos personales"
    return final


def tabla_carreiras(
    participaciones: pd.DataFrame,
    distancias: pd.DataFrame,
    meteo: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Devuelve `carreiras.csv`: una fila por carrera con su meteorología.

    `distancias` es datos/externos/distancias.csv (carrera_id, fecha, distancia_m).
    Si `meteo` es None, lee datos/externos/meteo.csv automáticamente.
    """
    n = participaciones.groupby("carrera_id").size().rename("n_participantes")
    orden = participaciones.groupby("carrera_id")["orden"].first().rename("orden")
    info = distancias.set_index("carrera_id")[["fecha", "distancia_m"]]
    final = pd.concat([orden, info, n], axis=1, join="inner").reset_index()
    final["distancia_km"] = final["distancia_m"] / 1000

    if meteo is None and RUTA_METEO_CSV.exists():
        meteo = pd.read_csv(RUTA_METEO_CSV)
    if meteo is not None:
        final = integrar_meteo_en_carreiras(final, meteo)

    columnas = [c for c in COLUMNAS_CARREIRAS if c in final.columns]
    final = final[columnas].sort_values("orden").reset_index(drop=True)
    assert int(final["n_participantes"].sum()) == len(participaciones)
    return final
