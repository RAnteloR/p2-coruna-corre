"""Tests de src/comparacion.py con datos inventados (sin personas reales ni red)."""

import pandas as pd

from src import comparacion as cmp

LLAVE = b"clave-de-prueba"


def _interim(carpeta, prefijo, filas):
    """Escribe datos/interim/<prefijo>carrera_01.csv crudo con filas (dorsal, nome, apelidos, sexo, tempo)."""
    crudo = pd.DataFrame(
        [
            {"posto": i + 1, "dorsal": d, "nome": n, "apelidos": a, "posto_sexo": f"{s}-{i + 1}",
             "posto_categoria": f"MS1{s}-{i + 1}", "tempo": t}
            for i, (d, n, a, s, t) in enumerate(filas)
        ]
    )
    crudo.to_csv(carpeta / f"{prefijo}carrera_01.csv", index=False)


def _ediciones(tmp_path):
    _interim(tmp_path, "ed2025_", [
        ("10", "Ana", "Pérez", "F", "00:30:00"),
        ("11", "Luis", "Gómez", "M", "00:25:00"),
        ("12", "Eva", "Ruiz", "F", "00:40:00"),
    ])
    _interim(tmp_path, "", [
        ("500", "ANA", "PEREZ", "F", "00:29:00"),   # misma persona, otro dorsal y otra grafía
        ("501", "Pablo", "Díaz", "M", "00:27:00"),
        ("502", "Luis", "Gómez", "M", "00:26:00"),
    ])
    a = cmp.cargar_edicion(2025, "ed2025_", llave=LLAVE, dir_interim=tmp_path)
    b = cmp.cargar_edicion(2026, "", llave=LLAVE, dir_interim=tmp_path)
    return a, b


def test_el_mismo_nombre_da_el_mismo_codigo_aunque_cambie_el_dorsal(tmp_path):
    a, b = _ediciones(tmp_path)
    assert len(set(a["codigo_persona"]) & set(b["codigo_persona"])) == 2
    medida = cmp.medir_dorsal_entre_ediciones(a, b)
    assert medida == {"personas_en_ambas": 2, "con_algun_dorsal_igual": 0}


def test_ediciones_anonimizadas_no_llevan_datos_personales(tmp_path):
    a, _ = _ediciones(tmp_path)
    assert not ({"nome", "apelidos", "dorsal"} & set(cmp.anonimizar(a).columns))


def test_repetidores(tmp_path):
    a, b = _ediciones(tmp_path)
    r = cmp.repetidores(a, b)
    assert r["repiten"] == 2 and r["personas_anterior"] == 3 and r["nuevas_en_actual"] == 1
    assert r["pct_de_anterior_que_vuelve"] == 66.7
    por_sexo = cmp.repetidores_por_grupo(a, b, "sexo")
    assert por_sexo.loc["F", "vuelven"] == 1 and por_sexo.loc["F", "personas"] == 2


def test_evolucion_de_tiempos(tmp_path):
    a, b = _ediciones(tmp_path)
    pares = cmp.evolucion_tiempos(a, b)
    assert sorted(pares["diferencia_s"]) == [-60, 60]  # Ana mejora 1 min, Luis empeora 1 min
    res = cmp.resumen_evolucion(pares)
    assert res.loc[1, "pares"] == 2 and res.loc[1, "pct_mejoran"] == 50.0


def test_cociente_tiempos_detecta_cambio_de_distancia():
    # Carrera 1 sin cambios; carrera 6 con un 20 % más de distancia para todos
    pares = pd.DataFrame({
        "orden": [1, 1, 1, 6, 6, 6],
        "tempo_anterior": [1800, 1500, 2400, 1500, 1800, 2100],
        "tempo_actual": [1800, 1500, 2400, 1800, 2160, 2520],
    })
    tabla = cmp.cociente_tiempos(pares)
    assert tabla.loc[1, "cociente_mediano"] == 1.0
    assert tabla.loc[6, "cociente_mediano"] == 1.2
    assert tabla.loc[6, "cociente_p25"] == tabla.loc[6, "cociente_p75"] == 1.2


def test_participacion_por_sexo(tmp_path):
    a, b = _ediciones(tmp_path)
    t = cmp.participacion_por_grupo(pd.concat([a, b]), "sexo")
    assert t[("participaciones", 2025)]["F"] == 2 and t[("participaciones", 2026)]["F"] == 1
