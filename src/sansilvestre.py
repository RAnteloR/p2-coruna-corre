"""San Silvestre da Coruña y su ligazón con el circuito (issue #13, opcional O2).

Pasos:
1. descargar_sansilvestre(): descarga la clasificación de la carrera principal de la última
   edición con las funciones comunes (src.obtencion / src.carreras) y la deja en
   datos/interim/sansilvestre.csv.
2. limpiar_sansilvestre(): saca sexo, categoría y tiempo con las mismas funciones de limpieza.
3. ligar_con_circuito(): no hay clave común (los dorsales son de otra carrera), así que se liga
   por NOMBRE NORMALIZADO con el mismo HMAC y la misma CHAVE que la ligazón del circuito.

Ninguna función imprime nombres ni dorsales: lo que sale de ligar_con_circuito() solo lleva
categoría, sexo y el resultado de la ligazón.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

from src.carreras import construir_interim, descargar_carrera
from src.config import DIR_INTERIM, DIR_RAW, leer_clave
from src.ligazon import clave_persona, codigo_hmac, nombre_completo
from src.limpieza import parsear_posto_categoria, parsear_posto_sexo, tiempo_a_segundos

# Última edición disputada: la de 2025 (la de 2026 es el 31/12/2026, después de hoy).
URL_RESULTADOS = "https://sansilvestrecoruna.com/gl/web/resultado/evento-3134"
# Carrera principal (Absoluta y Andaina); se dejan fuera la marcha nórdica y la carrera con perros.
URL_CARRERA_PRINCIPAL = "https://sansilvestrecoruna.com/gl/web/resultado/competicion-16683"
CARRERA_ID = "sansilvestre"
# La web no publica la fecha de la edición 2025. La San Silvestre se corre el 31 de diciembre
# (la ficha de 2026 la pone el 31/12/2026 a las 17:00), así que la de 2025 es el 31/12/2025.
FECHA = date(2025, 12, 31)

# Categorías de la San Silvestre ordenadas de más joven a mayor (JV = juvenil, SN = sénior,
# VT = veteranos A-D). Las adaptadas (silla, discapacidad visual e intelectual) y las filas sin
# categoría van aparte.
ORDEN_CATEGORIAS = ["JV1", "JV2", "SN", "VTA", "VTB", "VTC", "VTD"]
CATEGORIAS_ADAPTADAS = {"SILLA", "DVIS", "DINT"}


def descargar_sansilvestre(dir_raw: Path = DIR_RAW, dir_interim: Path = DIR_INTERIM) -> pd.DataFrame:
    """Descarga todas las páginas de la carrera principal y guarda datos/interim/sansilvestre.csv.

    Usa descargar_carrera() del circuito: User-Agent propio, pausa entre peticiones, bytes en
    datos/raw/sansilvestre/ y sin repetir peticiones si las páginas ya están en disco.
    """
    descargar_carrera(CARRERA_ID, URL_CARRERA_PRINCIPAL, dir_raw=dir_raw)
    return construir_interim(CARRERA_ID, dir_raw=dir_raw, dir_interim=dir_interim)


def limpiar_sansilvestre(crudo: pd.DataFrame) -> pd.DataFrame:
    """Tabla limpia de la San Silvestre: una fila por participante, todavía con nombre.

    - sexo: de "M-3" -> M; vacío en las filas sin categoría ("NO-1", posto_sexo "—").
    - categoria: el código de la San Silvestre sin la letra del sexo ("VTBM-12" -> VTB);
      SIN_CATEGORIA si viene como "NO-n".
    - tempo_s: tiempo en segundos. No se marcan tiempos imposibles con los límites del circuito
      (1 h), porque la carrera principal incluye la andaina y caminar 7,5 km lleva más de 1 h.
    """
    sexo = crudo["posto_sexo"].map(parsear_posto_sexo)
    categoria = crudo["posto_categoria"].map(parsear_posto_categoria)
    sin_categoria = crudo["posto_categoria"].str.fullmatch(r"NO-\d+")
    return pd.DataFrame({
        "nome": crudo["nome"],
        "apelidos": crudo["apelidos"],
        "posto": pd.to_numeric(crudo["posto"], errors="coerce").astype("Int64"),
        "sexo": sexo.map(lambda t: t[0]),
        "categoria": categoria.map(lambda t: t[0]).mask(sin_categoria, "SIN_CATEGORIA"),
        "tempo_s": crudo["tempo"].map(tiempo_a_segundos).astype("Int64"),
    })


def codigo_nombre(nome: pd.Series, apelidos: pd.Series, llave: bytes | None = None) -> pd.Series:
    """Código HMAC del nombre normalizado: la clave "N:..." de clave_persona() para quien no es inscrito.

    Es el mismo código que recibe en el circuito quien se liga por nombre, así que permite
    reconocer a una persona en las dos carreras sin guardar su nombre.
    """
    llave = llave if llave is not None else leer_clave()
    claves = [clave_persona(nombre_completo(n, a), "", inscrito=False) for n, a in zip(nome, apelidos)]
    return pd.Series([codigo_hmac(c, llave) for c in claves], index=nome.index)


def resumen_circuito_por_nombre(con_codigo: pd.DataFrame, llave: bytes | None = None) -> pd.DataFrame:
    """Una fila por nombre del circuito, con lo que hace falta para responder a la O2.

    `con_codigo` es la tabla del circuito con nombres y `codigo_persona` (la de C_01, salida de
    asignar_codigos). Devuelve, por `codigo_nombre`:
    - personas_circuito: cuántas personas distintas del circuito (codigo_persona) tienen ese nombre.
      Si es más de 1, el nombre es ambiguo (dos personas del circuito se llaman igual).
    - inscrito_circuito: si esa persona está en la lista de inscritos del circuito.
    - carreras: en cuántas carreras del circuito aparece.
    - categoria_circuito: su categoría en el circuito (para ver las edades).
    """
    tabla = con_codigo.assign(codigo_nombre=codigo_nombre(con_codigo["nome"], con_codigo["apelidos"], llave))
    return tabla.groupby("codigo_nombre").agg(
        personas_circuito=("codigo_persona", "nunique"),
        inscrito_circuito=("inscrito_circuito", "max"),
        carreras=("carrera_id", "nunique"),
        categoria_circuito=("categoria", "first"),
    )


def ligar_con_circuito(
    sansilvestre: pd.DataFrame, circuito: pd.DataFrame, llave: bytes | None = None
) -> pd.DataFrame:
    """Busca a cada participante de la San Silvestre en el circuito por su nombre normalizado.

    `sansilvestre` es la salida de limpiar_sansilvestre() y `circuito` la de
    resumen_circuito_por_nombre(). Devuelve una fila por participante, SIN nombre, con `ligazon`:
    - "en_circuito": el nombre aparece en el circuito y corresponde a una sola persona.
    - "no_en_circuito": el nombre no aparece en ninguna carrera del circuito.
    - "repetido_ss": el nombre sale más de una vez en la San Silvestre (son personas distintas,
      no se sabe cuál es la del circuito): no se liga.
    - "ambiguo_circuito": el nombre corresponde a varias personas del circuito: no se liga.
    """
    codigos = codigo_nombre(sansilvestre["nome"], sansilvestre["apelidos"], llave)
    resultado = sansilvestre.drop(columns=["nome", "apelidos"]).copy()
    resultado = resultado.join(circuito.reindex(codigos).set_axis(resultado.index))

    repetido = codigos.duplicated(keep=False)
    encontrado = resultado["personas_circuito"].notna()
    ambiguo = resultado["personas_circuito"].fillna(0) > 1
    resultado["ligazon"] = "no_en_circuito"
    resultado.loc[encontrado, "ligazon"] = "en_circuito"
    resultado.loc[ambiguo, "ligazon"] = "ambiguo_circuito"
    resultado.loc[repetido, "ligazon"] = "repetido_ss"

    # Solo cuentan como "del circuito" las ligazones seguras; el resto queda sin dato
    no_seguro = resultado["ligazon"] != "en_circuito"
    resultado.loc[no_seguro, ["inscrito_circuito", "carreras", "categoria_circuito"]] = pd.NA
    resultado = resultado.drop(columns="personas_circuito")
    resultado["inscrito_circuito"] = resultado["inscrito_circuito"].astype("boolean")
    resultado["carreras"] = resultado["carreras"].astype("Int64")
    assert len(resultado) == len(sansilvestre)
    return resultado


def ocultar_pequenos(tabla: pd.DataFrame | pd.Series, minimo: int = 5):
    """Sustituye los recuentos entre 1 y minimo-1 por "<5" para no mostrar grupos pequeños."""
    return tabla.map(lambda n: f"<{minimo}" if 0 < n < minimo else n)
