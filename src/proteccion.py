"""Funciones de protección de datos y estilo común de gráficas (Persona D).

Incluye:
- quitar_identificadores(tabla): elimina columnas con datos personales antes de mostrar.
- configurar_estilo_graficas(): aplica colores, fuente y tamaño comunes para todo el grupo.
- guardar_figura(figura, nombre_archivo): guarda la gráfica limpia en output/figuras/.
"""

from __future__ import annotations

from pathlib import Path
import re

import matplotlib.pyplot as plt
import pandas as pd
from src.config import DIR_OUTPUT

# Carpeta específica para las gráficas, separada de las entregas finales en output/
DIR_FIGURAS = DIR_OUTPUT / "figuras"

# Lista de columnas que identifican a una persona y nunca deben salir en pantalla
COLUMNAS_IDENTIFICADORAS = [
    "nome",
    "apelidos",
    "dorsal",
    "nombre",
    "apellidos",
    "nome_completo",
]

# Paleta de colores común del grupo (accesible y clara para comparar categorías/sexos)
PALETA_COLORES = [
    "#1f77b4",  # Azul principal
    "#ff7f0e",  # Naranja contraste
    "#2ca02c",  # Verde
    "#d62728",  # Rojo
    "#9467bd",  # Morado
    "#8c564b",  # Marrón
    "#e377c2",  # Rosa
    "#7f7f7f",  # Gris
]


def quitar_identificadores(tabla: pd.DataFrame) -> pd.DataFrame:
    """Elimina las columnas de nombre, apellidos y dorsal antes de enseñar una tabla.

    Se usa siempre en los notebooks antes de hacer un .head(), .sample() o mostrar
    cualquier fila, para cumplir con el RGPD y las normas del proyecto.
    """
    # Creamos una copia para no borrar sin querer los datos de la variable original
    tabla_segura = tabla.copy()

    # Buscamos cuáles de las columnas prohibidas están presentes en esta tabla
    columnas_a_borrar = [
        columna
        for columna in COLUMNAS_IDENTIFICADORAS
        if columna in tabla_segura.columns
    ]

    # Las eliminamos si existen
    if columnas_a_borrar:
        tabla_segura = tabla_segura.drop(columns=columnas_a_borrar)

    return tabla_segura


def configurar_estilo_graficas() -> None:
    """Configura el tamaño, letra y colores de matplotlib para que todas las gráficas
    del grupo parezcan hechas por la misma persona.
    """
    plt.rcParams["figure.figsize"] = (10, 6)
    plt.rcParams["figure.dpi"] = 120
    plt.rcParams["font.size"] = 11
    plt.rcParams["axes.titlesize"] = 14
    plt.rcParams["axes.titleweight"] = "bold"
    plt.rcParams["axes.labelsize"] = 12
    plt.rcParams["axes.grid"] = True
    plt.rcParams["grid.alpha"] = 0.3
    plt.rcParams["axes.prop_cycle"] = plt.cycler(color=PALETA_COLORES)


def guardar_figura(
    figura: plt.Figure,
    nombre_archivo: str,
    carpeta_destino: Path = DIR_FIGURAS,
) -> Path:
    """Guarda una gráfica en formato PNG en output/figuras/ sin bordes cortados.

    Si el nombre no termina en .png (en mayúsculas o minúsculas), se lo añade.
    """
    # Nos aseguramos de que la carpeta output/figuras/ exista
    carpeta_destino.mkdir(parents=True, exist_ok=True)

    # Usamos .lower() para que "grafica.PNG" no acabe como "grafica.PNG.png"
    if not nombre_archivo.lower().endswith(".png"):
        nombre_archivo = f"{nombre_archivo}.png"

    ruta_completa = carpeta_destino / nombre_archivo

    # bbox_inches="tight" evita que se corten los textos de los ejes al guardar
    figura.savefig(ruta_completa, dpi=150, bbox_inches="tight")
    return ruta_completa


# Mapa de categorías a tramos de edad (nivel 1: tramos medios)
MAPA_TRAMOS_NIVEL_1 = {
    "SUB20": "MENOR_23",
    "SUB23": "MENOR_23",
    "SNR": "SENIOR",
    "MS1": "MASTER_1_2",
    "MS2": "MASTER_1_2",
    "MS3": "MASTER_3_4",
    "MS4": "MASTER_3_4",
    "ESP": "OTRAS",
    "SIN_CATEGORIA": "OTRAS",
}

# Mapa de categorías a tramos de edad (nivel 2: tramos amplios)
MAPA_TRAMOS_NIVEL_2 = {
    "SUB20": "MENOR_35",
    "SUB23": "MENOR_35",
    "SNR": "MENOR_35",
    "MS1": "MASTER_35_MAS",
    "MS2": "MASTER_35_MAS",
    "MS3": "MASTER_35_MAS",
    "MS4": "MASTER_35_MAS",
    "ESP": "OTRAS",
    "SIN_CATEGORIA": "OTRAS",
}

# Mapa para prensa: fusionamos SUB20+SUB23 y ESP+SIN_CATEGORIA para reducir celdas pequeñas
MAPA_CATEGORIAS_PRENSA = {
    "SUB20": "SUB23_O_MENOR",
    "SUB23": "SUB23_O_MENOR",
    "SNR": "SNR",
    "MS1": "MS1",
    "MS2": "MS2",
    "MS3": "MS3",
    "MS4": "MS4",
    "ESP": "OTRAS",
    "SIN_CATEGORIA": "OTRAS",
}

AVISO_ORGANIZACION = (
    "AVISO DE CONFIDENCIALIDAD — ENTREGA PARA LA ORGANIZACIÓN DEL CIRCUITO\n"
    "======================================================================\n"
    "Este fichero (entrega_organizacion.csv) contiene datos personales\n"
    "(carrera_id, dorsal, nome y apelidos) para uso exclusivamente interno\n"
    "de la organización del circuito Coruña Corre (control de asistencia e\n"
    "incidencias).\n\n"
    "PROHIBICIÓN DE REENVÍO: Este documento NO puede reenviarse, compartirse,\n"
    "publicarse ni cederse a terceros, ni subirse al repositorio.\n"
)


def generalizar_tiempo_tramos(
    segundos: pd.Series,
    tamano_tramo_s: int = 300,
) -> pd.Series:
    """Agrupa un tiempo en segundos en tramos cerrados (por defecto cada 5 min = 300 s)."""
    if tamano_tramo_s <= 0:
        raise ValueError("El tamaño del tramo en segundos debe ser mayor que 0.")

    minutos_tramo = tamano_tramo_s // 60

    def _formatear(valor: object) -> str:
        if pd.isna(valor):
            return "SIN_TIEMPO"
        segundo_num = float(valor)
        if segundo_num < 0:
            return "NEGATIVO"
        indice = int(segundo_num // tamano_tramo_s)
        inicio_min = indice * minutos_tramo
        fin_min = inicio_min + minutos_tramo
        return f"{inicio_min:02d}-{fin_min:02d}_min"

    return segundos.apply(_formatear)


def generar_entrega_prensa(
    participaciones: pd.DataFrame,
    umbral_minimo: int = 5,
) -> pd.DataFrame:
    """Crea la tabla agregada para prensa o web municipal.

    Fusiona SUB20+SUB23 en SUB23_O_MENOR y ESP+SIN_CATEGORIA en OTRAS,
    suprime celdas menores que umbral_minimo y aplica supresión complementaria
    cuando en un grupo (carrera_id, sexo) queda solo una celda suprimida,
    evitando que pueda deducirse por resta con el total de la carrera.
    """
    tabla = participaciones.copy()
    tabla["sexo"] = tabla["sexo"].fillna("SIN_DATO")
    tabla["categoria_prensa"] = (
        tabla["categoria"].fillna("OTRAS").map(MAPA_CATEGORIAS_PRENSA).fillna("OTRAS")
    )

    conteo_completo = (
        tabla.groupby(["carrera_id", "sexo", "categoria_prensa"], as_index=False)
        .size()
        .rename(
            columns={
                "categoria_prensa": "categoria",
                "size": "n_participantes",
            }
        )
    )

    # Marcamos las celdas que caen por debajo del umbral mínimo
    conteo_completo["suprimida"] = conteo_completo["n_participantes"] < umbral_minimo

    # Supresión complementaria: si en (carrera_id, sexo) hay exactamente 1 celda
    # suprimida, ocultamos también la celda restante más pequeña de ese grupo
    for (_, _), grupo in conteo_completo.groupby(["carrera_id", "sexo"]):
        n_suprimidas = int(grupo["suprimida"].sum())
        activas = grupo[~grupo["suprimida"]]
        if n_suprimidas == 1 and not activas.empty:
            indice_extra = activas["n_participantes"].idxmin()
            conteo_completo.loc[indice_extra, "suprimida"] = True

    tabla_prensa = (
        conteo_completo[~conteo_completo["suprimida"]]
        .drop(columns=["suprimida"])
        .sort_values(["carrera_id", "sexo", "categoria"])
        .reset_index(drop=True)
    )

    return tabla_prensa


def generalizar_tramo_edad(
    categorias: pd.Series,
    nivel: int = 1,
) -> pd.Series:
    """Agrupa las categorías de edad en tramos más amplios para proteger la privacidad."""
    if nivel == 1:
        mapa = MAPA_TRAMOS_NIVEL_1
    elif nivel == 2:
        mapa = MAPA_TRAMOS_NIVEL_2
    else:
        raise ValueError("El nivel de generalización debe ser 1 o 2.")

    return categorias.fillna("OTRAS").map(mapa).fillna("OTRAS")


def calcular_k_anonimato(
    tabla: pd.DataFrame,
    cuasi_identificadores: list[str],
) -> int:
    """Calcula el valor k de k-anonimato para una tabla."""
    if tabla.empty:
        return 0

    tamano_grupos = tabla.groupby(cuasi_identificadores, dropna=False).size()
    return int(tamano_grupos.min())


def generar_entrega_investigacion(
    participaciones: pd.DataFrame,
    nivel_generalizacion: int = 1,
    tamano_tramo_tiempo_s: int = 300,
) -> pd.DataFrame:
    """Prepara la tabla fila a fila para el equipo de investigación.

    Mantiene el código HMAC (codigo_persona), quita nombres, dorsales, puestos
    exactos y 'orden' (redundante con carrera_id), y generaliza categoría y tiempo.
    """
    tabla = quitar_identificadores(participaciones)
    tabla["sexo"] = tabla["sexo"].fillna("SIN_DATO")
    tabla["tramo_edad"] = generalizar_tramo_edad(
        tabla["categoria"],
        nivel=nivel_generalizacion,
    )
    tabla["tramo_tiempo"] = generalizar_tiempo_tramos(
        tabla["tempo_s"],
        tamano_tramo_s=tamano_tramo_tiempo_s,
    )

    columnas_investigacion = [
        "codigo_persona",
        "carrera_id",
        "sexo",
        "tramo_edad",
        "tramo_tiempo",
        "tempo_marca",
        "inscrito_circuito",
    ]
    columnas_presentes = [c for c in columnas_investigacion if c in tabla.columns]

    resultado = tabla[columnas_presentes]
    if "codigo_persona" in resultado.columns:
        resultado = resultado.sort_values("codigo_persona")

    return resultado.reset_index(drop=True)


def generar_entrega_organizacion(carpeta_interim: Path) -> pd.DataFrame:
    """Genera el listado privado de quién corrió cada carrera para la organización.

    Filtra solo ficheros carrera_XX.csv (ignorando carrera_XX_limpia.csv) y
    conserva únicamente carrera_id, dorsal, nome y apelidos.
    """
    archivos_carreras = sorted(
        archivo
        for archivo in carpeta_interim.glob("carrera_*.csv")
        if re.fullmatch(r"carrera_\d+\.csv", archivo.name)
    )
    if not archivos_carreras:
        raise FileNotFoundError(
            f"No se encontraron archivos carrera_XX.csv en {carpeta_interim}"
        )

    tablas_por_carrera = []
    columnas_necesarias = ["dorsal", "nome", "apelidos"]

    for archivo in archivos_carreras:
        datos_carrera = pd.read_csv(archivo)
        columnas_presentes = [
            c for c in columnas_necesarias if c in datos_carrera.columns
        ]
        tabla_minima = datos_carrera[columnas_presentes].copy()
        tabla_minima.insert(0, "carrera_id", archivo.stem)
        tablas_por_carrera.append(tabla_minima)

    return pd.concat(tablas_por_carrera, ignore_index=True)
