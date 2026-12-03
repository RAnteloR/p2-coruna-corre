import pandas as pd
import pytest
from src.proteccion import (
    AVISO_ORGANIZACION,
    calcular_k_anonimato,
    generalizar_tiempo_tramos,
    generalizar_tramo_edad,
    generar_entrega_investigacion,
    generar_entrega_organizacion,
    generar_entrega_prensa,
    quitar_identificadores,
)


def test_quitar_identificadores_elimina_datos_personales():
    tabla_con_datos = pd.DataFrame({
        "carrera_id": ["carrera_01"],
        "dorsal": ["1234"],
        "nome": ["Carlos"],
        "apelidos": ["Prueba"],
        "posto": [10],
        "tempo_s": [1500],
    })

    tabla_limpia = quitar_identificadores(tabla_con_datos)

    assert "nome" not in tabla_limpia.columns
    assert "apelidos" not in tabla_limpia.columns
    assert "dorsal" not in tabla_limpia.columns
    assert "posto" in tabla_limpia.columns
    assert "tempo_s" in tabla_limpia.columns


def test_quitar_identificadores_no_modifica_tabla_original():
    tabla_original = pd.DataFrame({
        "dorsal": ["1234"],
        "nome": ["Carlos"],
        "apelidos": ["Prueba"],
        "posto": [10],
    })

    _ = quitar_identificadores(tabla_original)

    assert "nome" in tabla_original.columns
    assert "apelidos" in tabla_original.columns
    assert "dorsal" in tabla_original.columns


def test_quitar_identificadores_en_tabla_sin_identificadores():
    tabla_sin_identificadores = pd.DataFrame({
        "carrera_id": ["carrera_01"],
        "posto": [10],
        "tempo_s": [1500],
    })

    resultado = quitar_identificadores(tabla_sin_identificadores)

    assert list(resultado.columns) == ["carrera_id", "posto", "tempo_s"]
    assert len(resultado) == 1


def test_generar_entrega_prensa_supresion_y_complementaria():
    # En carrera_01 / M: SNR tiene 10, MS1 tiene 6 y ESP tiene 2 (se suprime ESP y
    # por supresión complementaria se oculta también MS1=6 para no deducirlo por resta)
    datos_prueba = pd.DataFrame({
        "carrera_id": ["carrera_01"] * 18,
        "sexo": ["M"] * 18,
        "categoria": ["SNR"] * 10 + ["MS1"] * 6 + ["ESP"] * 2,
    })

    tabla_prensa = generar_entrega_prensa(datos_prueba, umbral_minimo=5)

    assert len(tabla_prensa) == 1
    assert tabla_prensa.loc[0, "categoria"] == "SNR"
    assert tabla_prensa.loc[0, "n_participantes"] == 10


def test_generalizar_tramo_edad_y_tiempo():
    categorias = pd.Series(["SUB20", "SNR", "MS1", "MS4", "ESP"])
    assert list(generalizar_tramo_edad(categorias, nivel=1)) == [
        "MENOR_23",
        "SENIOR",
        "MASTER_1_2",
        "MASTER_3_4",
        "OTRAS",
    ]
    assert list(generalizar_tramo_edad(categorias, nivel=2)) == [
        "MENOR_35",
        "MENOR_35",
        "MASTER_35_MAS",
        "MASTER_35_MAS",
        "OTRAS",
    ]

    with pytest.raises(ValueError):
        generalizar_tramo_edad(categorias, nivel=3)

    tramos_tiempo = generalizar_tiempo_tramos(pd.Series([1200, 1505, None]), tamano_tramo_s=300)
    assert list(tramos_tiempo) == ["20-25_min", "25-30_min", "SIN_TIEMPO"]


def test_calcular_k_anonimato_devuelve_grupo_mas_pequeno():
    tabla = pd.DataFrame({
        "carrera_id": ["carrera_01"] * 7,
        "sexo": ["M"] * 5 + ["F"] * 2,
        "tramo_edad": ["SENIOR"] * 7,
    })

    assert calcular_k_anonimato(tabla, ["carrera_id", "sexo", "tramo_edad"]) == 2
    assert calcular_k_anonimato(tabla.iloc[0:0], ["carrera_id"]) == 0


def test_generar_entrega_investigacion_sin_identificadores_ni_orden():
    datos_prueba = pd.DataFrame({
        "codigo_persona": [f"hash_{i}" for i in range(3)],
        "carrera_id": ["carrera_01"] * 3,
        "orden": [1] * 3,
        "sexo": ["F"] * 3,
        "categoria": ["SNR"] * 3,
        "nome": ["Persona"] * 3,
        "dorsal": ["100"] * 3,
        "posto": [1, 2, 3],
        "tempo_s": [1500, 1510, 1520],
        "tempo_marca": ["ok"] * 3,
        "inscrito_circuito": [True] * 3,
    })

    tabla_inv = generar_entrega_investigacion(datos_prueba)

    assert "nome" not in tabla_inv.columns
    assert "dorsal" not in tabla_inv.columns
    assert "posto" not in tabla_inv.columns
    assert "orden" not in tabla_inv.columns
    assert "tramo_edad" in tabla_inv.columns
    assert "tramo_tiempo" in tabla_inv.columns


def test_generar_entrega_organizacion_ignora_limpia_y_solo_columnas_minimas(tmp_path):
    # Creamos carrera_01.csv y un carrera_01_limpia.csv que NO debe duplicar filas
    pd.DataFrame({
        "posto": [1, 2],
        "dorsal": ["101", "102"],
        "nome": ["Ana", "Luis"],
        "apelidos": ["Gomez", "Perez"],
        "tempo": ["00:20:00", "00:21:00"],
    }).to_csv(tmp_path / "carrera_01.csv", index=False)

    pd.DataFrame({
        "carrera_id": ["carrera_01", "carrera_01"],
        "dorsal": ["101", "102"],
        "nome": ["Ana", "Luis"],
        "apelidos": ["Gomez", "Perez"],
        "tempo_s": [1200, 1260],
    }).to_csv(tmp_path / "carrera_01_limpia.csv", index=False)

    tabla_org = generar_entrega_organizacion(tmp_path)

    assert list(tabla_org.columns) == ["carrera_id", "dorsal", "nome", "apelidos"]
    assert len(tabla_org) == 2
    assert list(tabla_org["carrera_id"]) == ["carrera_01", "carrera_01"]
    assert AVISO_ORGANIZACION.strip()

def test_generar_entrega_investigacion_ordena_por_codigo_persona():
    tabla = pd.DataFrame({
        "codigo_persona": ["zzz999", "aaa111", "mmm555"],
        "carrera_id": ["carrera_01", "carrera_01", "carrera_01"],
        "sexo": ["M", "M", "M"],
        "categoria": ["SENIOR", "SENIOR", "SENIOR"],
        "tempo_s": [1200, 1250, 1300],
        "tempo_marca": ["ok", "ok", "ok"],
        "inscrito_circuito": [True, True, False],
    })

    entrega = generar_entrega_investigacion(tabla)

    assert list(entrega["codigo_persona"]) == ["aaa111", "mmm555", "zzz999"]
    