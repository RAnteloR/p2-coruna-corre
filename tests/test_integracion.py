"""Tests de la integración y la ligazón (issue #10). Solo datos inventados.

Ejecutar desde la raíz del repo:  python -m pytest
"""

import pandas as pd
import pytest

from src.integracion import (
    COLUMNAS_CARREIRAS,
    COLUMNAS_PARTICIPACIONES,
    asignar_codigos,
    contar_casos_dudosos,
    decidir_dorsal_fiable,
    medir_dorsales,
    tabla_carreiras,
    tabla_participaciones,
    unir_carreras,
)
from src.ligazon import codigo_hmac

LLAVE = b"clave-inventada-solo-para-tests"


def _carrera(carrera_id, orden, personas):
    """Tabla limpia inventada. `personas` = lista de (nome, apelidos, dorsal)."""
    filas = [
        {
            "carrera_id": carrera_id, "orden": str(orden), "dorsal": dorsal, "nome": nome,
            "apelidos": apelidos, "posto": str(i + 1), "sexo": "F", "posto_sexo": str(i + 1),
            "categoria": "SNR", "posto_categoria": str(i + 1), "tempo_s": str(1500 + 60 * i),
            "tempo_marca": "ok",
        }
        for i, (nome, apelidos, dorsal) in enumerate(personas)
    ]
    return pd.DataFrame(filas)


@pytest.fixture
def inscritos():
    return pd.DataFrame({"nome": ["Ana", "Luis"], "apelidos": ["López", "Gómez"], "dorsal": ["10", "11"]})


@pytest.fixture
def dos_carreras():
    c1 = _carrera("carrera_01", 1, [("Ana", "López", "10"), ("Luis", "Gómez", "11"),
                                    ("Eva", "Ruiz", "500"), ("Raúl", "Díaz", "501")])
    c2 = _carrera("carrera_02", 2, [("Ana", "López", "10"), ("Luis", "Gómez", "11"),
                                    ("Eva", "Ruiz", "620"), ("Marta", "Sanz", "501")])
    return [c1, c2]


def test_unir_no_pierde_ni_duplica_filas_y_marca_inscritos(dos_carreras, inscritos):
    unida = unir_carreras(dos_carreras, inscritos)
    assert len(unida) == 8
    assert unida["inscrito_circuito"].tolist() == [True, True, False, False] * 2


def test_dorsal_no_fiable_si_cambia_de_dorsal_o_se_reparte_entre_personas(dos_carreras, inscritos):
    medidas = medir_dorsales(unir_carreras(dos_carreras, inscritos))
    assert medidas["nombres_en_varias_carreras"] == 1     # Eva corre las dos carreras
    assert medidas["nombres_con_varios_dorsales"] == 1    # ... con dorsal 500 y 620
    assert medidas["dorsales_en_varias_carreras"] == 1    # el 501 sale en las dos
    assert medidas["dorsales_con_varios_nombres"] == 1    # ... pero de dos personas distintas
    assert decidir_dorsal_fiable(medidas) is False


def test_dorsal_fiable_si_nunca_se_contradice(inscritos):
    c1 = _carrera("carrera_01", 1, [("Eva", "Ruiz", "500"), ("Raúl", "Díaz", "501")])
    c2 = _carrera("carrera_02", 2, [("Eva", "Ruiz", "500"), ("Raúl", "Díaz", "501")])
    medidas = medir_dorsales(unir_carreras([c1, c2], inscritos))
    assert decidir_dorsal_fiable(medidas) is True


def test_sin_repetidos_no_hay_evidencia_y_el_dorsal_no_es_fiable(inscritos):
    c1 = _carrera("carrera_01", 1, [("Eva", "Ruiz", "500")])
    medidas = medir_dorsales(unir_carreras([c1], inscritos))
    assert decidir_dorsal_fiable(medidas) is False


def test_codigos_inscrito_por_dorsal_y_no_inscrito_por_nombre(dos_carreras, inscritos):
    con_codigo = asignar_codigos(unir_carreras(dos_carreras, inscritos), dorsal_fiable=False, llave=LLAVE)
    ana = con_codigo[con_codigo["nome"] == "Ana"]["codigo_persona"]
    assert ana.nunique() == 1 and ana.iloc[0] == codigo_hmac("D:10", LLAVE)
    # Eva cambia de dorsal (500 -> 620): con el nombre sigue siendo la misma persona
    eva = con_codigo[con_codigo["nome"] == "Eva"]["codigo_persona"]
    assert eva.nunique() == 1 and eva.iloc[0] == codigo_hmac("N:EVA RUIZ", LLAVE)
    assert len(con_codigo) == 8


def test_mismo_nombre_con_guion_o_espacio_es_la_misma_persona(inscritos):
    c1 = _carrera("carrera_01", 1, [("María-José", "Pérez-Oca", "700")])
    c2 = _carrera("carrera_02", 2, [("María José", "Pérez Oca", "800")])
    con_codigo = asignar_codigos(unir_carreras([c1, c2], inscritos), dorsal_fiable=False, llave=LLAVE)
    assert con_codigo["codigo_persona"].nunique() == 1


def test_mismo_nombre_en_una_carrera_son_personas_distintas_y_no_ligables(inscritos):
    c1 = _carrera("carrera_01", 1, [("Eva", "Ruiz", "500"), ("Eva", "Ruiz", "502"), ("Raúl", "Díaz", "501")])
    con_codigo = asignar_codigos(unir_carreras([c1], inscritos), dorsal_fiable=False, llave=LLAVE)
    assert con_codigo["ligable"].tolist() == [False, False, True]
    assert con_codigo["codigo_persona"].nunique() == 3     # cada "Eva Ruiz" tiene su propio código
    dudosos = contar_casos_dudosos(con_codigo)
    assert dudosos["filas_no_ligadas"] == 2
    assert dudosos["mismo_codigo_en_una_carrera"] == 0     # ya no queda ningún código repetido
    assert dudosos["personas_distintas"] == 3


def test_no_ligable_no_se_une_con_la_misma_persona_de_otra_carrera(inscritos):
    c1 = _carrera("carrera_01", 1, [("Eva", "Ruiz", "500"), ("Eva", "Ruiz", "502")])
    c2 = _carrera("carrera_02", 2, [("Eva", "Ruiz", "600")])
    con_codigo = asignar_codigos(unir_carreras([c1, c2], inscritos), dorsal_fiable=False, llave=LLAVE)
    assert con_codigo["codigo_persona"].nunique() == 3     # no se arriesga a juntar a ninguna


def test_inscrito_cruzado_solo_por_nombre_usa_el_dorsal_de_la_lista(inscritos):
    # En la carrera 2 Ana corre con el dorsal 999 en vez del 10 de la lista de inscritos
    c1 = _carrera("carrera_01", 1, [("Ana", "López", "10")])
    c2 = _carrera("carrera_02", 2, [("Ana", "López", "999")])
    unida = unir_carreras([c1, c2], inscritos)
    assert unida["tipo_cruce"].tolist() == ["ambos", "solo_nombre"]
    assert unida["dorsal_circuito"].tolist() == ["10", "10"]
    con_codigo = asignar_codigos(unida, dorsal_fiable=False, llave=LLAVE)
    assert con_codigo["codigo_persona"].nunique() == 1     # sigue siendo la misma persona


def test_casos_dudosos_detecta_mismas_palabras_en_otro_orden(inscritos):
    c1 = _carrera("carrera_01", 1, [("Eva", "Ruiz Soto", "500")])
    c2 = _carrera("carrera_02", 2, [("Ruiz Soto", "Eva", "510")])
    con_codigo = asignar_codigos(unir_carreras([c1, c2], inscritos), dorsal_fiable=False, llave=LLAVE)
    dudosos = contar_casos_dudosos(con_codigo)
    assert dudosos["personas_distintas"] == 2              # el orden distinto crea dos códigos
    assert dudosos["conjuntos_de_palabras_con_varios_codigos"] == 1


def test_tablas_finales_sin_datos_personales_y_con_las_columnas_del_contrato(dos_carreras, inscritos):
    con_codigo = asignar_codigos(unir_carreras(dos_carreras, inscritos), dorsal_fiable=False, llave=LLAVE)
    participaciones = tabla_participaciones(con_codigo)
    assert list(participaciones.columns) == COLUMNAS_PARTICIPACIONES
    assert not ({"nome", "apelidos", "dorsal"} & set(participaciones.columns))
    assert len(participaciones) == 8
    assert not participaciones.duplicated(subset=["codigo_persona", "carrera_id"]).any()


def test_tabla_carreiras(dos_carreras, inscritos):
    con_codigo = asignar_codigos(unir_carreras(dos_carreras, inscritos), dorsal_fiable=False, llave=LLAVE)
    distancias = pd.DataFrame({
        "carrera_id": ["carrera_01", "carrera_02"],
        "fecha": ["2026-03-14", "2026-04-12"],
        "distancia_m": [6625.0, 6700.0],
    })
    carreiras = tabla_carreiras(tabla_participaciones(con_codigo), distancias)
    assert list(carreiras.columns) == COLUMNAS_CARREIRAS
    assert carreiras["n_participantes"].tolist() == [4, 4]
    assert carreiras["distancia_km"].tolist() == [6.625, 6.7]
    assert carreiras["orden"].tolist() == [1, 2]

def test_tabla_carreiras_integra_meteo(dos_carreras, inscritos):
    con_codigo = asignar_codigos(unir_carreras(dos_carreras, inscritos), dorsal_fiable=False, llave=LLAVE)
    distancias = pd.DataFrame({
        "carrera_id": ["carrera_01", "carrera_02"],
        "fecha": ["2026-03-14", "2026-04-12"],
        "distancia_m": [6625.0, 6700.0],
    })
    meteo = pd.DataFrame({
        "fecha": ["2026-03-14", "2026-04-12"],
        "temp_media": [10.9, 9.6],
        "temp_max": [12.8, 13.4],
        "precip_mm": [8.3, 2.3],
        "temp_salida": [11.0, 9.8],
        "precip_salida_mm": [0.0, 0.2],
    })
    carreiras = tabla_carreiras(tabla_participaciones(con_codigo), distancias, meteo=meteo)
    assert list(carreiras.columns) == COLUMNAS_CARREIRAS
    assert carreiras["temp_max"].tolist() == [12.8, 13.4]
    assert carreiras["precip_salida_mm"].tolist() == [0.0, 0.2]