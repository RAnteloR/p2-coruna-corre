"""Tests de la San Silvestre y su ligazón con el circuito (issue #13). Solo datos inventados.

Ejecutar desde la raíz del repo:  python -m pytest
"""

import pandas as pd

from src.ligazon import codigo_hmac
from src.sansilvestre import (
    codigo_nombre,
    ligar_con_circuito,
    limpiar_sansilvestre,
    ocultar_pequenos,
    resumen_circuito_por_nombre,
)

LLAVE = b"clave-inventada-solo-para-tests"


def _crudo(personas):
    """Tabla cruda de la San Silvestre. `personas` = lista de (nome, apelidos, posto_sexo, posto_categoria)."""
    return pd.DataFrame([
        {"posto": str(i + 1), "dorsal": str(900 + i), "nome": n, "apelidos": a,
         "posto_sexo": ps, "posto_categoria": pc, "tempo": "00:40:00"}
        for i, (n, a, ps, pc) in enumerate(personas)
    ])


def _circuito(filas):
    """Tabla del circuito ya con código. `filas` = lista de (nome, apelidos, codigo, carrera, inscrito, categoria)."""
    return pd.DataFrame([
        {"nome": n, "apelidos": a, "codigo_persona": c, "carrera_id": carrera,
         "inscrito_circuito": ins, "categoria": cat}
        for n, a, c, carrera, ins, cat in filas
    ])


def test_limpiar_saca_sexo_categoria_y_tiempo():
    limpia = limpiar_sansilvestre(_crudo([
        ("Ana", "López", "F-1", "VTBF-1"),
        ("Luis", "Gómez", "M-1", "SNM-1"),
        ("Eva", "Ruiz", "—", "NO-1"),
    ]))
    assert limpia["sexo"].tolist()[:2] == ["F", "M"] and pd.isna(limpia["sexo"].iloc[2])
    assert limpia["categoria"].tolist() == ["VTB", "SN", "SIN_CATEGORIA"]
    assert limpia["tempo_s"].tolist() == [2400, 2400, 2400]


def test_codigo_nombre_es_el_de_la_ligazon_por_nombre_del_circuito():
    codigo = codigo_nombre(pd.Series(["María-José"]), pd.Series(["Núñez"]), LLAVE).iloc[0]
    assert codigo == codigo_hmac("N:MARIA JOSE NUNEZ", LLAVE)


def test_ligar_clasifica_cada_caso_y_no_devuelve_nombres():
    ss = limpiar_sansilvestre(_crudo([
        ("Ana", "López", "F-1", "VTBF-1"),     # está en el circuito (2 carreras, inscrita)
        ("Luis", "Gómez", "M-1", "SNM-1"),     # no está en el circuito
        ("Eva", "Ruiz", "F-2", "SNF-1"),       # dos Eva Ruiz en la San Silvestre
        ("Eva", "Ruiz", "F-3", "VTAF-1"),
        ("Raúl", "Díaz", "M-2", "VTAM-1"),     # dos personas del circuito se llaman así
    ]))
    circuito = resumen_circuito_por_nombre(_circuito([
        ("Ana", "López", "c1", "carrera_01", True, "MS2"),
        ("Ana", "López", "c1", "carrera_02", True, "MS2"),
        ("Eva", "Ruiz", "c2", "carrera_01", False, "SNR"),
        ("Raúl", "Díaz", "c3", "carrera_01", False, "MS1"),
        ("Raúl", "Díaz", "c4", "carrera_02", True, "MS1"),
    ]), LLAVE)
    ligada = ligar_con_circuito(ss, circuito, LLAVE)

    assert ligada["ligazon"].tolist() == [
        "en_circuito", "no_en_circuito", "repetido_ss", "repetido_ss", "ambiguo_circuito",
    ]
    assert ligada.loc[0, "inscrito_circuito"] and ligada.loc[0, "carreras"] == 2
    assert ligada.loc[0, "categoria_circuito"] == "MS2"
    # Lo no seguro queda sin dato del circuito
    assert ligada.loc[1:, "inscrito_circuito"].isna().all()
    assert not ({"nome", "apelidos", "dorsal"} & set(ligada.columns))
    assert len(ligada) == len(ss)


def test_ocultar_pequenos():
    assert ocultar_pequenos(pd.Series([0, 1, 4, 5, 30])).tolist() == [0, "<5", "<5", 5, 30]
