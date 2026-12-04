# P2 · Coruña Corre — scraping y análisis

Proyecto de Sistemas de Big Data (UD1): descarga automática y responsable de los resultados
del circuito Coruña Corre, limpieza, integración entre carreras, análisis y protección de los
datos personales según el destinatario.

**Qué hace el proyecto**

1. Descubre y descarga las 6 carreras ya disputadas de la edición 2026 del circuito (más la lista de
   inscritos), con pausa entre peticiones, User-Agent propio y caché local.
2. Limpia las tablas, controla su calidad y une las carreras en una sola tabla, sustituyendo a cada
   persona por un código pseudónimo (HMAC-SHA256 con una clave del grupo).
3. Responde a las preguntas del enunciado (por ejemplo, inscritos frente a corredores «por proba»).
4. Prepara las entregas para cada destinatario aplicando la protección de datos que le corresponde.
5. Partes opcionales: meteorología (O1), San Silvestre (O2), edición anterior 2025 (O3) y clasificación del circuito (O4).

**Ningún nombre, apellido ni dorsal aparece en las salidas de los notebooks, en las figuras ni en el
repositorio**: los datos con nombres solo existen en local (`datos/raw/` e `interim/`, ignorados por git).

**Índice:** [Fuentes](#fuentes) · [Estructura](#estructura) · [Cómo ejecutarlo](#cómo-ejecutarlo) ·
[Legalidad](#legalidad-y-protección-de-datos) · [Calidad y limpieza](#informe-de-calidad-y-decisiones-de-limpieza) ·
[Integración](#integración-y-unión-de-personas) · [Entregas](#entregas-por-destinatario) ·
[Opcionales](#partes-opcionales) · [Presentación](#presentación) · [Reparto](#reparto-del-trabajo) ·
[Uso de la IA](#uso-de-la-ia)

## Fuentes

| Fuente | Dirección | Fecha de descarga / consulta | Uso |
|---|---|---|---|
| Resultados de las carreras (edición 2026) | <https://corunacorre.com/gl/web/resultado/> | 01/12/2026 | Una tabla por carrera (categoría Absoluta) |
| Lista de inscritos del circuito | <https://corunacorre.com/gl/web/inscripcion/listado/> | 25/11/2026 | Distinguir inscritos de corredores por proba |
| Clasificación del circuito (opcional O4) | <https://corunacorre.com/es/web/resultado/edicion-63/clasificacion/157> | 24/11/2026 | Clasificación general del circuito |
| Regulamento do Circuíto | <https://ccnorte.com/uploads/eventos/liga-reglamento-69a1a19e9c6f3.pdf> | consultado 18/11/2026 | Puntuación, distancias y cierres de control (`datos/externos/`) |
| Edición 2025 (opcional O3) | <https://corunacorre.com/gl/web/resultado/> (enlace «2025») | 01/12/2026 | Comparación entre ediciones |
| San Silvestre da Coruña 2025, carrera principal (opcional O2) | <https://sansilvestrecoruna.com/gl/web/resultado/evento-3134> | 03/12/2026 | Quién pasa de la San Silvestre al circuito |
| Open-Meteo, API histórica (opcional O1) | <https://archive-api.open-meteo.com/v1/archive> | 02/12/2026 | Temperatura y precipitación (CC BY 4.0) |

Los ficheros de `datos/externos/` (`categorias.csv`, `distancias.csv`, `puntuacion.md`) los hemos
escrito a mano a partir del regulamento; `meteo.csv` ya está en el repositorio y se regenera con
`python -m src.meteorologia` (hace una petición a Open-Meteo). Si `meteo.csv` existe, C_01 añade la
meteorología a `carreiras.csv` automáticamente.

La parte legal (robots.txt, condiciones de uso y RGPD) está en [Legalidad y protección de datos](#legalidad-y-protección-de-datos).

## Estructura

```
datos/
  raw/        páginas descargadas en bytes (no se suben)
  interim/    tablas extraídas que todavía tienen nombres (no se suben)
  clean/      participaciones.csv y carreiras.csv pseudonimizadas (no se suben)
  externos/   ficheros hechos por nosotros o de otras fuentes
notebooks/    notebooks numerados del pipeline
src/          código común (config, obtención, limpieza, integración…), importado desde los notebooks
tests/        tests de las funciones comunes (sin peticiones reales)
docs/         contrato de datos, informe de calidad y otra documentación
output/       entregas para cada destinatario
presentacion/ presentación en PDF
```

## Cómo ejecutarlo

Requisitos: Python 3.12 o superior (probado también con 3.14), conexión a internet la primera vez
y la clave `CHAVE` del grupo.

1. **Clonar y entrar en la carpeta**
   ```bash
   git clone https://github.com/RAnteloR/p2-coruna-corre.git
   cd p2-coruna-corre
   ```
2. **Crear y activar el entorno e instalar las dependencias**
   - Windows (PowerShell):
     ```powershell
     py -3.12 -m venv .venv
     .venv\Scripts\Activate.ps1
     pip install -r requirements.txt
     ```
   - Linux / macOS / WSL:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     pip install -r requirements.txt
     ```
3. **Configurar la clave**: copiar `.env.example` como `.env` y rellenar `CHAVE=` con la clave común
   del grupo (se pide por el canal privado; nunca se sube al repositorio). Sin ella los notebooks que calculan códigos (C_01, A_04, B_03 y C_03)
   fallan con el mensaje «Falta CHAVE». **Debe ser la misma clave para todo el grupo**, o los códigos
   de persona no coincidirán.
4. **Comprobar la instalación** (sin peticiones reales): `python -m pytest`
5. **Ejecutar los notebooks de `notebooks/` en este orden**, con el kernel del `.venv`
   (en VS Code: «Seleccionar kernel» → `.venv`; o `jupyter lab` desde el entorno) y «Run All»:

   | Orden | Notebook | Qué hace | Necesita antes |
   |---|---|---|---|
   | 1 | `A_01_descarga.ipynb` | Explica y prueba `descargar()` (opcional, solo demostración) | — |
   | 2 | `A_02_carreras.ipynb` | Descubre y descarga las 6 carreras → `datos/raw/`, `datos/interim/carrera_XX.csv` | — |
   | 3 | `D_01_inscritos_cruce.ipynb` | Descarga la lista de inscritos → `datos/interim/inscritos.csv` | 2 |
   | 4 | `B_01_limpieza_calidad.ipynb` | Perfil de calidad y limpieza → `datos/interim/carrera_XX_limpia.csv` y `docs/perfil_calidad.csv` | 2 |
   | 5 | `C_01_ligazon.ipynb` | Une las carreras limpias, pseudonimiza → `datos/clean/participaciones.csv` y `carreiras.csv` | 3, 4, `.env` |
   | 6 | `C_02_analisis_p1_p2.ipynb` | Preguntas 1 y 2 → `output/figuras/c02_*.png` | 5 |
   | 7 | `D_02_analisis_p3_p4.ipynb` | Preguntas 3 y 4 → `output/figuras/d02_*.png` | 5 |
   | 8 | `A_03_analisis_p5_p6_p7.ipynb` | Preguntas 5, 6 y 7 → `output/figuras/a03_*.png` | 5 |
   | 9 | `B_02_analisis_p8_p9.ipynb` | Preguntas 8 y 9 → `output/figuras/b02_*.png` | 5 |
   | 10 | `D_03_entregas.ipynb` | Entregas por destinatario → `output/` | 2, 5 |
   | 11 | `D_04_opcional_meteorologia.ipynb` | O1: analiza la meteorología (`datos/externos/meteo.csv`, ya incluido en el repositorio) | 5 |
   | 12 | `C_03_opcional_sansilvestre.ipynb` | O2: descarga la San Silvestre 2025 → `datos/interim/sansilvestre.csv` y la liga con el circuito | 3, 4, `.env` |
   | 13 | `A_04_opcional_edicion_anterior.ipynb` | O3: descarga la edición 2025 y la compara con la actual | 5, `.env` |
   | 14 | `B_03_opcional_clasificacion.ipynb` | O4: descarga la clasificación publicada y la compara con la nuestra | 3, 5, `.env` |

   La primera ejecución de los pasos 2, 3, 12, 13 y 14 hace peticiones reales con pausa de 1,5 s (varios
   minutos en total). Después todo se lee de la caché de `datos/raw/`, así que repetir es rápido y no
   vuelve a llamar a la web. Para forzar una nueva descarga, borra la carpeta correspondiente de `datos/raw/`.

   Los datos de `datos/raw/`, `interim/` y `clean/` no se suben (llevan nombres o son derivados), por
   eso hay que generarlos con estos pasos en cada máquina.

Las rutas de datos y la lectura de la clave están en `src/config.py`
(`from src.config import DIR_RAW, DIR_INTERIM, DIR_CLEAN, leer_clave`).

### Descarga común (`src/obtencion.py`)

La función está en un módulo `.py` y no dentro de un notebook para que **todos los notebooks
importen la misma**, sin copiarla. `notebooks/A_01_descarga.ipynb` explica cómo funciona y la prueba.

Todas las peticiones pasan por `descargar(url, destino=None)`:

- **User-Agent propio** que identifica el proyecto y un contacto.
- **Pausa** de 1,5 s entre peticiones reales (el mínimo pedido es 1 s).
- **Guarda en bytes** en `datos/raw/<dominio>/<camino>.html`, sin decodificar.
- **Sin repetir**: si el fichero ya existe, se lee del disco y no se hace ninguna petición.
- Reintenta hasta 3 veces, con espera creciente, si el servidor falla (429/5xx) o se cae la conexión.
- Escribe primero un `.part` y luego lo renombra, para que una descarga cortada no quede como buena.

```python
from src.obtencion import descargar
html = descargar("https://corunacorre.com/gl/web/resultado/evento-3210")  # bytes
```

### Carreras reales (`src/carreras.py`, HITO 1)

`notebooks/A_02_carreras.ipynb` ejecuta los tres pasos y solo muestra recuentos:

1. `descubrir_carreras()`: parte de `/web/resultado/` y sigue **Edición Actual → Por evento →
   carrera → categorías**. La Absoluta se busca por el texto del enlace y se excluye la
   carrera que aún no se había corrido en la fecha fija `FECHA_CORTE` (22/11/2026, en `src/config.py`): se excluye toda carrera con fecha ≥ `FECHA_CORTE`. Devuelve `carrera_id, orden, fecha, url_absoluta`.
2. `descargar_todas()`: pide `?page=1, 2, ...` hasta que no hay filas o enlace «Seguinte» y
   guarda cada página en `datos/raw/<carrera_id>/pagina_N.html` (una segunda ejecución no hace peticiones).
3. `construir_todas()`: crea `datos/interim/carrera_XX.csv` (columnas crudas `posto, dorsal,
   nome, apelidos, posto_sexo, posto_categoria, tempo`) y guarda la comprobación de filas en
   `docs/comprobacion_filas.csv`.

## Legalidad y protección de datos

### 1. Revisión de `robots.txt` y condiciones técnicas de las fuentes
Antes de realizar las descargas se han comprobado los ficheros `robots.txt` y los textos legales de la web principal y de las fuentes opcionales (consultados el **17/11/2026** y **18/11/2026**):

| Fuente | URL de `robots.txt` (consulta: 17/11/2026) | Resultado técnico | Textos legales y condiciones aplicables (consulta: 18/11/2026) |
|---|---|---|---|
| **Coruña Corre** (carreras, inscritos y clasificación 04) | `https://corunacorre.com/robots.txt` | Redirige (`302`) a `/gl/robots.txt` y devuelve `404 Not Found` (no existe). | [Nota legal](https://corunacorre.com/gl/web/nota/legal/), [Política de privacidade](https://corunacorre.com/gl/web/politica/privacidad/) y [Regulamento do Circuíto (PDF)](https://ccnorte.com/uploads/eventos/liga-reglamento-69a1a19e9c6f3.pdf). Titular de la web: *MULTISPORTS GALICIA, S.L.* (plataforma *CCNorte Desarrollo* / `ccnorte.com`). |
| **San Silvestre Coruña** (Opcional 02) | `https://sansilvestrecoruna.com/robots.txt` | Redirige (`302`) a `/gl/robots.txt` y devuelve `404 Not Found` (no existe). | [Nota legal](https://sansilvestrecoruna.com/gl/web/nota/legal/), [Política de privacidade](https://sansilvestrecoruna.com/gl/web/politica/privacidad/) y [Reglamento](https://ccnorte.com/e/3395/reglamento) (plataforma `ccnorte.com`). |
| **Open-Meteo** (Fuente elegida para Opcional 01) | `https://open-meteo.com/robots.txt` | Devuelve `200 OK` con `User-agent: *` y `Allow: /`. | [Términos de uso](https://open-meteo.com/en/terms) y [Licencia](https://open-meteo.com/en/license): los **datos** meteorológicos se publican bajo licencia abierta **CC BY 4.0** (exige atribución/cita de la fuente), mientras que las **condiciones del servicio de la API gratuita** limitan su uso a fines **no comerciales** (como este proyecto académico). |
| **MeteoGalicia** (Revisada como alternativa descartada) | `https://www.meteogalicia.gal/robots.txt` | Devuelve `404 Not Found` (no existe). | [Aviso legal de la Xunta de Galicia](https://www.xunta.gal/aviso-legal-do-portal). Se descarta en favor de la API histórica de Open-Meteo por ofrecer datos tabulares directos y limpios. |

**¿Qué significa que no exista `robots.txt` (`404 Not Found`)?**
La ausencia de `robots.txt` indica que el servidor no ha definido restricciones técnicas de rastreo por rutas para bots, pero **no exime de cumplir el resto del marco legal**:
1. **Nota legal y uso responsable del servidor:** Queda prohibido realizar peticiones masivas que dañen o sobrecarguen la plataforma (`ccnorte.com` / *MULTISPORTS GALICIA, S.L.*). Nuestro módulo `src/obtencion.py` aplica una pausa mínima de 1,5 segundos entre peticiones, utiliza un `User-Agent` identificativo del proyecto académico y guarda las respuestas en caché local (`datos/raw/`) para no repetir peticiones.
2. **Propiedad intelectual (derechos sobre la web y las bases de datos):** Según la [Nota legal](https://corunacorre.com/gl/web/nota/legal/), *MULTISPORTS GALICIA, S.L.* es titular de los derechos de propiedad intelectual de la web. La extracción en este trabajo se realiza exclusivamente con fines docentes y de análisis estadístico dentro de la asignatura, citando las fuentes y fechas de acceso.
3. **Normativa de protección de datos (RGPD y LOPDGDD):** Los datos publicados en las clasificaciones mantienen su carácter de datos personales y no pueden ser republicados ni expuestos fuera de su finalidad original.

### 2. Aviso legal del circuito y tratamiento de datos personales
Según el [Regulamento do Circuíto Coruña Corre](https://ccnorte.com/uploads/eventos/liga-reglamento-69a1a19e9c6f3.pdf) y la [Política de privacidade](https://corunacorre.com/gl/web/politica/privacidad/), los participantes consienten la publicación de su **nombre, apellidos, dorsal, sexo, categoría, club y tiempos** con la finalidad de gestionar la competición y garantizar la transparencia de las clasificaciones deportivas.

En este proyecto tratamos dichos datos aplicando el principio de **minimización y protección desde el diseño**:
- **Qué datos personales aparecen en origen:** `nome`, `apelidos` y `dorsal` (junto con `sexo`, `categoria` y `tempo`).
- **Para qué se usan:** Únicamente en local dentro de las fases internas (`interim/`) para poder enlazar las participaciones de una misma persona entre distintas carreras y cruzarlas con la lista de inscritos.
- **Medidas técnicas que se aplican en el proyecto:**
  1. **No publicación en el repositorio:** `.gitignore` bloquea `datos/raw/`, `datos/interim/`, `datos/clean/` y el fichero `.env`.
  2. **Ocultación en notebooks (`src/proteccion.py`):** La función `quitar_identificadores(tabla)` elimina `nome`, `apelidos` y `dorsal` antes de mostrar cualquier tabla en pantalla.
  3. **Pseudonimización con HMAC (`src/ligazon.py`):** Los identificadores directos se sustituyen por un código HMAC-SHA256 (`codigo_persona`, 12 caracteres) generado con una clave secreta compartida por canal privado (`CHAVE` en `.env`), lo que impide revertir el identificador sin la clave (ver «Integración y unión de personas»).
  4. **Agregación, generalización y $k$-anonimato en las entregas (`output/`):** para prensa solo hay datos agregados; para investigación se eliminan los identificadores directos, se generalizan los cuasi-identificadores y se calcula $k$; la entrega nominal para la organización no se sube al repositorio (ver [Entregas por destinatario](#entregas-por-destinatario)).

## Informe de calidad y decisiones de limpieza

El informe completo está en [`docs/informe_calidad.md`](docs/informe_calidad.md) y el perfil de cada carrera en `notebooks/B_01_limpieza_calidad.ipynb` (recuentos en `docs/perfil_calidad.csv`). Las funciones de limpieza están en `src/limpieza.py`, con sus tests.

**Resumen:** los datos venían bastante limpios (sin vacíos, sin duplicados y con el sexo siempre coherente con la categoría). Estos son los problemas que encontramos y lo que decidimos:

| Problema | Dimensión | Filas | Decisión |
|---|---|---|---|
| Personas sin sexo ni categoría (`NO-n` y `—`) | Completitud | 17 | Se conservan como `SIN_CATEGORIA`, sin sexo |
| Tiempos de más de 10 h en Volta a Oza | Exactitud | 3 | Se marcan como `imposible`, no se corrigen |
| Categoría especial `ESP` | Validez | 3 | Se mantiene como categoría propia |
| Volta a Oza sin regulamento | Completitud | 659 | Límites generales: 12 min y 1 h |
| Carreras de distinta distancia (5,85–6,7 km) | Consistencia | — | Tiempo mínimo según la distancia; en el análisis se usa ritmo o percentil |
| Códigos distintos en carreras y circuito (`SNR`/`SN`…) | Consistencia | — | `datos/externos/categorias.csv` guarda los dos |

**Decisiones de limpieza:**
- **No se borra ninguna fila.** Lo raro se marca o se deja vacío (5.390 filas antes y después).
- **Tiempos:** se pasan a segundos y se marcan como `ok`, `faltante` o `imposible`. Es imposible si es negativo, más rápido de 2:30 min/km (el ritmo del récord del mundo) o más de 1 h (el cierre de control del regulamento).
- **Puesto por sexo y por categoría:** se separan (`M-3` → M y 3; `MS2M-1` → MS2, M y 1).
- Salen 6 ficheros `datos/interim/carrera_XX_limpia.csv` con las columnas de `docs/contrato_datos.md` (no se suben: llevan nombres).

## Integración y unión de personas

Se hace en `notebooks/C_01_ligazon.ipynb` con las funciones de `src/integracion.py` y `src/ligazon.py`
(tests en `tests/test_integracion.py` y `tests/test_ligazon.py`). La clave de persona y las tablas
finales están definidas en [`docs/contrato_datos.md`](docs/contrato_datos.md) (secciones 2 a 5).

### Cómo se ligaron las personas

1. **Unión de las carreras.** Se juntan las 6 tablas limpias (5.390 filas; la unión no pierde ni
   duplica ninguna) y se cruzan con la lista de inscritos del circuito (2.345 personas) usando
   `src/cruce.py`. Cada fila queda marcada con `inscrito_circuito`.
2. **Clave de persona** (figura 4 del enunciado): para los inscritos, el **dorsal** del circuito; para
   quien corre por proba, el dorsal solo si es fiable y, si no, el **nombre normalizado** (mayúsculas,
   sin tildes, sin guiones ni espacios dobles).
3. **Código pseudónimo:** HMAC-SHA256 de la clave con la clave secreta `CHAVE` de `.env`; se guardan
   12 caracteres en `codigo_persona`. Después se borran nombre, apellidos y dorsal.

Resultado: **5.390 participaciones de 2.438 personas distintas** en `datos/clean/participaciones.csv`.

### Qué se comprobó del dorsal

Para quien corre por proba se midió si el dorsal identifica siempre a la misma persona entre carreras
(1.477 filas):

| Comprobación | Resultado |
|---|---|
| Nombres que aparecen en 2 o más carreras | 183, y **180 cambian de dorsal** |
| Dorsales que aparecen en 2 o más carreras | 292, y **291 son de personas distintas** |

El dorsal de quien corre por proba se asigna de nuevo en cada carrera, así que **no es fiable** y para
ellos se liga por nombre normalizado (`decidir_dorsal_fiable()`, con un margen de error del 1 %).

### Casos dudosos y decisiones

Cómo se cruzó cada fila con la lista de inscritos:

| Tipo de cruce | Filas | Qué significa | Decisión |
|---|---|---|---|
| `ambos` | 3.841 | Coinciden nombre y dorsal | Inscrito; clave = dorsal |
| `solo_nombre` | 72 | Coincide el nombre, pero el dorsal de esa carrera es otro | Inscrito; se usa el dorsal de la lista para que siga siendo la misma persona |
| `solo_dorsal` | 15 | Coincide el dorsal, pero el nombre no | No inscrito; se liga por nombre |
| `homonimo` | 2 | Mismo nombre que un inscrito que ya aparece en esa carrera con su dorsal | No inscrito (es otra persona); se liga por nombre |
| `ninguno` | 1.460 | No coincide nada | No inscrito; se liga por nombre |

Posibles errores que quedan:

- **Falsos positivos** (dos personas tomadas como una):
  - **Seguros: 17 filas.** Su clave sale más de una vez en una misma carrera, y nadie corre dos veces
    la misma prueba. Cada una recibe un código propio ligado a esa carrera y se marca
    `ligable = False`: **no se unen con ninguna otra carrera**. Preferimos perder su historial
    (falso negativo) a mezclar a personas distintas.
  - **Sin detectar:** dos personas por proba con el mismo nombre que corren carreras distintas, o
    nombres que solo difieren en una tilde o en una eñe, reciben el mismo código. No se puede
    saber sin otro dato (fecha de nacimiento, club), así que se acepta como limitación.
- **Falsos negativos** (una persona tomada como dos):
  - **5 conjuntos de palabras** aparecen con más de un código (por ejemplo, nombre y apellidos en
    otro orden). No se corrigen automáticamente porque pueden ser dos personas distintas.
  - Un nombre escrito de forma distinta en dos carreras (errata, nombre compuesto abreviado) da dos
    códigos y no se detecta.

Los casos dudosos detectados son pocos: 17 filas no ligadas (0,3 % de las participaciones) y 5
conjuntos de palabras con varios códigos (frente a 2.438 personas). Por eso consideramos fiables en
conjunto los análisis por persona (P3–P9). El riesgo se concentra en quien corre por proba, que se
liga por nombre.

## Entregas por destinatario

Se generan con `notebooks/D_03_entregas.ipynb` a partir de `src/proteccion.py` (tests en
`tests/test_proteccion.py`). Cada destinatario recibe solo lo que necesita:

| Destinatario | Fichero en `output/` | Contenido | Técnicas | ¿En el repositorio? |
|---|---|---|---|---|
| Prensa o web municipal | `entrega_prensa.csv` | Recuentos por carrera, sexo y categoría | Agregación, fusión de categorías, supresión de celdas pequeñas | Sí |
| Equipo de investigación | `entrega_investigacion.csv` | Una fila por persona y carrera | Pseudonimización HMAC, generalización, cálculo de $k$ | No ($k = 1$) |
| Organización del circuito | `entrega_organizacion.csv` y `LEEME_entrega_organizacion.txt` | Quién corrió cada carrera | Minimización y prohibición de reenvío | No |

### Prensa o web municipal

- **Datos:** `carrera_id`, `sexo`, `categoria` y `n_participantes` (69 filas; recogen 5.317 de las 5.390
  participaciones, el 98,65 %).
- **Técnicas:** agregación; `SUB20` y `SUB23` se fusionan en `SUB23_O_MENOR` y `ESP` y `SIN_CATEGORIA` en `OTRAS`;
  se suprimen las celdas con menos de 5 personas; y si en una carrera y sexo queda una sola celda suprimida, se
  suprime también la menor de las restantes (**supresión complementaria**).
- **Por qué:** una nota de prensa solo necesita cifras. Una celda muy pequeña, o una única celda oculta que se
  pueda deducir restando del total, permitiría señalar a personas concretas con las clasificaciones públicas.

### Equipo de investigación

- **Datos:** `codigo_persona`, `carrera_id`, `sexo`, `tramo_edad`, `tramo_tiempo`, `tempo_marca` e
  `inscrito_circuito`.
- **Técnicas:**
  - **Pseudonimización:** `codigo_persona` es un HMAC-SHA256 con la clave del grupo. Permite estudiar la
    evolución de una persona sin saber quién es.
  - **Eliminación:** fuera nombre, apellidos, dorsal, puestos exactos (`posto`, `posto_sexo`, `posto_categoria`)
    y `orden` (repite lo que dice `carrera_id`), porque con ellos se localiza a la persona en la clasificación
    pública.
  - **Generalización:** la categoría pasa a tramo de edad (`MENOR_23`, `SENIOR`, `MASTER_1_2`, `MASTER_3_4`,
    `OTRAS`) y el tiempo en segundos a tramos de 5 minutos.
- **Cálculo de $k$:** $k$ es el tamaño del grupo más pequeño de filas con los mismos cuasi-identificadores
  (`carrera_id`, `sexo`, `tramo_edad`, `tramo_tiempo`). Con $k = 1$ hay al menos una fila única. Probamos dos
  niveles de edad (el 2 solo distingue `MENOR_35`, `MASTER_35_MAS` y `OTRAS`) y cuatro anchos de tramo:

  | Nivel de edad | Tramo de tiempo | $k$ | Grupos con menos de 5 personas |
  |---|---|---|---|
  | 1 | 5 min | 1 | 108 de 293 |
  | 1 | 10 min | 1 | 57 de 176 |
  | 1 | 15 min | 1 | 37 de 141 |
  | 1 | 30 min | 1 | 24 de 104 |
  | 2 | 5 min | 1 | 46 de 172 |
  | 2 | 10 min | 1 | 31 de 103 |
  | 2 | 15 min | 1 | 17 de 82 |
  | 2 | 30 min | 1 | 13 de 58 |

- **Decisión:** ninguna combinación sube de $k = 1$ y, además, el `codigo_persona` estable enlaza la trayectoria
  de cada persona entre carreras. La entrega se genera en local (nivel 1, tramos de 5 minutos) y **no se sube al
  repositorio** (está en `.gitignore`). Los datos siguen siendo personales (pseudonimizados, no anónimos).

### Organización del circuito

- **Datos necesarios:** `carrera_id` (en qué prueba), `dorsal` (identificador usado el día de la carrera) y
  `nome` y `apelidos` (para resolver incidencias y reclamaciones). 5.390 filas.
- **Datos que no se incluyen:** tiempos, puestos, sexo y categoría, porque no hacen falta para saber quién corrió.
- **Técnica y motivo:** minimización. La organización necesita identificar a las personas, así que no se
  pseudonimiza; se protege dando lo mínimo y limitando su uso.
- **Confidencialidad:** es de uso interno y **no se puede reenviar a terceros**. El aviso acompaña al fichero en
  `LEEME_entrega_organizacion.txt`. Ninguno de los dos se sube al repositorio.

## Partes opcionales

### O1 · Meteorología (`src/meteorologia.py`, `notebooks/D_04_opcional_meteorologia.ipynb`)

- **Fichero de datos:** `datos/externos/meteo.csv` (`fecha`, `temp_media`, `temp_max`, `precip_mm`, `temp_salida`, `precip_salida_mm`).
- **Fuente:** API histórica de **Open-Meteo** (`https://archive-api.open-meteo.com/v1/archive`, licencia CC BY 4.0) para las coordenadas de A Coruña (`43.3713, -8.3960`, zona horaria `Europe/Madrid`). Open-Meteo ofrece datos de un **modelo de reanálisis meteorológico** (no lecturas directas de una estación física concreta).
- **Fecha de descarga:** `02/12/2026` (con caché local en `datos/raw/meteo/open_meteo_coruna.json`).
- **Integración:** `tabla_carreiras()` en `src/integracion.py` une automáticamente `datos/externos/meteo.csv` por fecha al generar `datos/clean/carreiras.csv`.
- **¿Influye la lluvia en la participación?** No se puede concluir. Con las 6 carreras, la correlación entre la
  lluvia del día y el porcentaje de corredores por proba es casi nula (`r = -0,11`). Con la lluvia a la hora de
  salida (`r = -0,66`), o quitando Torre de Hércules (`r = -0,93`), aparece un indicio, pero depende casi por
  completo de una sola carrera (San Pedro de Visma).
- **¿Influye la temperatura en los tiempos?** No se puede concluir. En las 5 carreras con distancia conocida,
  el ritmo es algo más lento con más calor (`r = 0,54` con la temperatura máxima), pero las medianas varían muy
  poco (5,30–5,52 min/km) y el recorrido pesa tanto o más que el tiempo atmosférico.

### O2 · San Silvestre da Coruña (`src/sansilvestre.py`, `notebooks/C_03_opcional_sansilvestre.ipynb`)

- **Fuente:** carrera principal (Absoluta y Andaina) de la San Silvestre da Coruña 2025, en <https://sansilvestrecoruna.com/gl/web/resultado/evento-3134> (descargada el 03/12/2026 con la función común; 215 páginas y 5.366 filas → `datos/interim/sansilvestre.csv`, no se sube).
- **Fecha:** 31/12/2025. La web no la publica para 2025; se deduce de la ficha de 2026 (31/12/2026, 17:00) y de que la carrera es siempre el 31 de diciembre. Las 6 carreras del circuito son posteriores (la primera, 73 días después).
- **Ligazón:** por nombre normalizado, con el mismo HMAC que el circuito (no hay clave común). Los nombres repetidos en la San Silvestre o de varias personas del circuito no se ligan (20 personas). El cruce de la categoría de la San Silvestre con la del circuito muestra muy pocos falsos positivos; los falsos negativos (nombres escritos distinto) no se pueden medir.
- **Respuestas:** de 5.346 personas, **718 (13,4 %)** corrieron después alguna carrera del circuito y **461** se inscribieron. Vuelven más los hombres (14,8 % frente a 11,5 %) y los mayores (del 12,2 % en Sénior al 20,6 % en `VTD`).

### O3 · Edición anterior (`src/comparacion.py`, `notebooks/A_04_opcional_edicion_anterior.ipynb`)

- **Descarga:** edición 2025 (`edicion-58`, enlace «2025» del histórico de `/web/resultado/`) con el **mismo
  scraper**, sin duplicar código: `descubrir_carreras(url_edicion, prefijo="ed2025_")` (el prefijo evita pisar
  los ficheros de 2026). El formato de la web no ha cambiado. Comprobación de filas en
  `docs/comprobacion_filas_ed2025.csv`.
- **Ligazón:** se limpia con `limpiar_carrera` y se liga por **nombre normalizado** con el mismo HMAC, porque el
  dorsal no se conserva de un año a otro. Se comparan las 6 carreras comunes (la 7.ª de 2026 no se ha corrido).
- **Participación:** el perfil es casi igual. Hay un 1,9 % más de participaciones (5.290 → 5.390) con menos
  personas distintas (2.605 → 2.440 códigos); las mujeres pasan del 33,9 % al 32,7 % de las participaciones.
- **Quién repite:** 967 personas corren en las dos ediciones (37,6 % de las de 2025). Vuelven más los hombres
  (42,8 %) que las mujeres (29,3 %), y más las categorías máster que la sénior.
- **Tiempos:** en cinco carreras no cambian (mediana de la diferencia +1 s en 1.565 pares). La 6.ª (Ventorrillo)
  se excluye porque el recorrido cambió: a las mismas personas el tiempo se les multiplica por 1,19.

### O4 · Clasificación del circuito (`notebooks/B_03_opcional_clasificacion.ipynb`)

- **Fuente:** clasificación individual publicada en <https://corunacorre.com/es/web/resultado/edicion-63/clasificacion/157> (descargada el 24/11/2026 con la función común; 21 páginas y 515 filas, de las que 409 son adultos).
- **Cálculo:** nuestra clasificación con el art. 9 del regulamento (`datos/externos/puntuacion.md`): solo inscritos, puntos = puesto en la general, mínimo 5 carreras y cuentan las 5 mejores. Salen 303 personas.
- **Comparación persona a persona:** se emparejan por nombre normalizado → dorsal de la lista de inscritos → mismo código HMAC. Las 86 personas que no corrieron Novo Mesoiro tienen **exactamente los mismos puntos** en las dos.
- **Diferencias:** la web ya cuenta Novo Mesoiro (7.ª carrera) y nosotros no, por la fecha de corte. Por eso tiene 106 personas más: todas tienen 4 de nuestras 6 carreras y llegan a 5 con Novo Mesoiro.

## Presentación

La presentación de la defensa, en PDF, está en la carpeta [`presentacion/`](presentacion/)
(issue [#36](https://github.com/RAnteloR/p2-coruna-corre/issues/36)).

## Reparto del trabajo

| Persona | Parte base | Preguntas | Opcional |
|---|---|---|---|
| A ([RAnteloR](https://github.com/RAnteloR)) | Descarga común y extracción de carreras; README base y final; revisión de notebooks | 5, 6 y 7 | O3 Edición anterior |
| B ([raquelccarreraA](https://github.com/raquelccarreraA)) | Contrato de columnas, regulamento, calidad y limpieza; README de calidad | 8 y 9 | O4 Clasificación |
| C ([ilensf](https://github.com/ilensf)) | Normalización de nombres, HMAC, ligazón e integración; README de integración | 1 y 2 | O2 San Silvestre |
| D ([carlosOvies-dev](https://github.com/carlosOvies-dev)) | Convenciones, legalidad, inscritos y cruce; entregas por destinatario | 3 y 4 | O1 Meteorología |

### Issues y pull requests

| Persona | Issues | Pull requests propias | Pull requests revisadas |
|---|---|---|---|
| A | [#3](https://github.com/RAnteloR/p2-coruna-corre/issues/3), [#7](https://github.com/RAnteloR/p2-coruna-corre/issues/7), [#11](https://github.com/RAnteloR/p2-coruna-corre/issues/11), [#15](https://github.com/RAnteloR/p2-coruna-corre/issues/15), [#20](https://github.com/RAnteloR/p2-coruna-corre/issues/20), [#23](https://github.com/RAnteloR/p2-coruna-corre/issues/23), [#24](https://github.com/RAnteloR/p2-coruna-corre/issues/24), [#36](https://github.com/RAnteloR/p2-coruna-corre/issues/36) | [#26](https://github.com/RAnteloR/p2-coruna-corre/pull/26), [#27](https://github.com/RAnteloR/p2-coruna-corre/pull/27), [#31](https://github.com/RAnteloR/p2-coruna-corre/pull/31), [#37](https://github.com/RAnteloR/p2-coruna-corre/pull/37), [#39](https://github.com/RAnteloR/p2-coruna-corre/pull/39), [#40](https://github.com/RAnteloR/p2-coruna-corre/pull/40), [#51](https://github.com/RAnteloR/p2-coruna-corre/pull/51) | [#30](https://github.com/RAnteloR/p2-coruna-corre/pull/30), [#34](https://github.com/RAnteloR/p2-coruna-corre/pull/34), [#38](https://github.com/RAnteloR/p2-coruna-corre/pull/38), [#43](https://github.com/RAnteloR/p2-coruna-corre/pull/43), [#44](https://github.com/RAnteloR/p2-coruna-corre/pull/44) (de D) |
| B | [#4](https://github.com/RAnteloR/p2-coruna-corre/issues/4), [#9](https://github.com/RAnteloR/p2-coruna-corre/issues/9), [#12](https://github.com/RAnteloR/p2-coruna-corre/issues/12), [#16](https://github.com/RAnteloR/p2-coruna-corre/issues/16), [#21](https://github.com/RAnteloR/p2-coruna-corre/issues/21) | [#28](https://github.com/RAnteloR/p2-coruna-corre/pull/28), [#33](https://github.com/RAnteloR/p2-coruna-corre/pull/33), [#41](https://github.com/RAnteloR/p2-coruna-corre/pull/41), [#42](https://github.com/RAnteloR/p2-coruna-corre/pull/42), [#46](https://github.com/RAnteloR/p2-coruna-corre/pull/46), [#47](https://github.com/RAnteloR/p2-coruna-corre/pull/47), [#48](https://github.com/RAnteloR/p2-coruna-corre/pull/48) | [#26](https://github.com/RAnteloR/p2-coruna-corre/pull/26), [#27](https://github.com/RAnteloR/p2-coruna-corre/pull/27), [#31](https://github.com/RAnteloR/p2-coruna-corre/pull/31), [#37](https://github.com/RAnteloR/p2-coruna-corre/pull/37), [#39](https://github.com/RAnteloR/p2-coruna-corre/pull/39), [#40](https://github.com/RAnteloR/p2-coruna-corre/pull/40), [#51](https://github.com/RAnteloR/p2-coruna-corre/pull/51) (de A) |
| C | [#5](https://github.com/RAnteloR/p2-coruna-corre/issues/5), [#10](https://github.com/RAnteloR/p2-coruna-corre/issues/10), [#13](https://github.com/RAnteloR/p2-coruna-corre/issues/13), [#17](https://github.com/RAnteloR/p2-coruna-corre/issues/17), [#22](https://github.com/RAnteloR/p2-coruna-corre/issues/22) | [#29](https://github.com/RAnteloR/p2-coruna-corre/pull/29), [#35](https://github.com/RAnteloR/p2-coruna-corre/pull/35), [#45](https://github.com/RAnteloR/p2-coruna-corre/pull/45), [#49](https://github.com/RAnteloR/p2-coruna-corre/pull/49), [#50](https://github.com/RAnteloR/p2-coruna-corre/pull/50) | [#28](https://github.com/RAnteloR/p2-coruna-corre/pull/28), [#33](https://github.com/RAnteloR/p2-coruna-corre/pull/33), [#41](https://github.com/RAnteloR/p2-coruna-corre/pull/41), [#42](https://github.com/RAnteloR/p2-coruna-corre/pull/42), [#46](https://github.com/RAnteloR/p2-coruna-corre/pull/46), [#47](https://github.com/RAnteloR/p2-coruna-corre/pull/47), [#48](https://github.com/RAnteloR/p2-coruna-corre/pull/48) (de B) |
| D | [#6](https://github.com/RAnteloR/p2-coruna-corre/issues/6), [#8](https://github.com/RAnteloR/p2-coruna-corre/issues/8), [#14](https://github.com/RAnteloR/p2-coruna-corre/issues/14), [#18](https://github.com/RAnteloR/p2-coruna-corre/issues/18), [#19](https://github.com/RAnteloR/p2-coruna-corre/issues/19) | [#30](https://github.com/RAnteloR/p2-coruna-corre/pull/30), [#34](https://github.com/RAnteloR/p2-coruna-corre/pull/34), [#38](https://github.com/RAnteloR/p2-coruna-corre/pull/38), [#43](https://github.com/RAnteloR/p2-coruna-corre/pull/43), [#44](https://github.com/RAnteloR/p2-coruna-corre/pull/44) | [#29](https://github.com/RAnteloR/p2-coruna-corre/pull/29), [#35](https://github.com/RAnteloR/p2-coruna-corre/pull/35), [#45](https://github.com/RAnteloR/p2-coruna-corre/pull/45), [#49](https://github.com/RAnteloR/p2-coruna-corre/pull/49), [#50](https://github.com/RAnteloR/p2-coruna-corre/pull/50) (de C) |

Cada tarea se hizo en su rama y entró en `main` por pull request aprobada por otra persona
(A revisa a D, B a A, C a B y D a C; sobre el papel de la IA en las revisiones, ver [Uso de la IA](#uso-de-la-ia)). La presentación ([#36](https://github.com/RAnteloR/p2-coruna-corre/issues/36)) la preparamos entre todas las personas del grupo.

## Uso de la IA

### Uso del grupo

De manera grupal, la IA (**Claude Code**, de Anthropic, y **Gemini**, de Google) nos ha ayudado en la **elaboración del código** y nos ha hecho **algunas propuestas**.
**Todas las decisiones las hemos tomado nosotros**, igual que la comprobación de si el resultado es correcto.
En las **pull requests**, la revisión general la hacía la IA.

### Persona A (descarga, edición anterior, preguntas 5 a 7 y README)

Se utilizó Claude Code (Anthropic) como herramienta de apoyo general en cada una de sus tareas:

- **Descarga común y estructura del repositorio** ([#3](https://github.com/RAnteloR/p2-coruna-corre/issues/3)): apoyo en la programación de `descargar()`
  y de sus tests.
- **Obtención de las carreras** ([#7](https://github.com/RAnteloR/p2-coruna-corre/issues/7)): apoyo en el código que descubre las carreras, recorre las
  páginas y comprueba las filas.
- **Edición anterior, O3** ([#11](https://github.com/RAnteloR/p2-coruna-corre/issues/11)): apoyo en la descarga, la ligazón y la comparación entre ediciones.
- **Preguntas 5, 6 y 7** ([#15](https://github.com/RAnteloR/p2-coruna-corre/issues/15)): apoyo en el análisis y las gráficas, y verificación de las cifras
  citadas en el texto.
- **README base** ([#20](https://github.com/RAnteloR/p2-coruna-corre/issues/20)): apoyo en la redacción de la descripción, las fuentes y la guía de ejecución.
- **Notebooks ejecutados** ([#23](https://github.com/RAnteloR/p2-coruna-corre/issues/23)): apoyo en la revisión de que se ejecutan y no muestran datos
  personales.
- **README final** ([#24](https://github.com/RAnteloR/p2-coruna-corre/issues/24)): apoyo para reunir las secciones, contrastar las cifras con las salidas de
  los notebooks y recopilar las issues y pull requests.

### Persona B (calidad y limpieza, preguntas 8 y 9 y O4)

Se utilizó Claude Code (Anthropic) como herramienta de apoyo en cada una de sus tareas:

- **Contrato de columnas y regulamento** ([#4](https://github.com/RAnteloR/p2-coruna-corre/issues/4)): apoyo para resumir el regulamento y pasar
  categorías, distancias y puntuación a `datos/externos/`.
- **Calidad y limpieza** ([#9](https://github.com/RAnteloR/p2-coruna-corre/issues/9)): apoyo en la programación de las funciones de limpieza y de sus tests.
- **Preguntas 8 y 9** ([#16](https://github.com/RAnteloR/p2-coruna-corre/issues/16)): apoyo en el análisis y las gráficas, y en conceptos como el percentil
  por sexo o la regresión a la media.
- **Clasificación del circuito, O4** ([#12](https://github.com/RAnteloR/p2-coruna-corre/issues/12)): apoyo en el cálculo de la clasificación y la comparación
  con la publicada.
- **README de calidad** ([#21](https://github.com/RAnteloR/p2-coruna-corre/issues/21)): apoyo en la redacción.
- **Revisión de pull requests** (de A): apoyo para revisar el código y redactar los comentarios.

### Persona C (ligazón, integración y preguntas 1 y 2)

Se utilizó Claude Code (Anthropic) como herramienta de apoyo en tres tareas:

- **Verificación de datos:** contrastar los recuentos y las cifras de los notebooks con las tablas
  de las que salen.
- **Consulta de conceptos:** aclarar aspectos técnicos del enunciado que no estaban claros, como la
  pseudonimización con HMAC o la clave de persona de la figura 4.
- **Asistencia en la programación:** apoyo en la escritura y depuración del código y de los tests.

### Persona D (legalidad, inscritos, preguntas 3 y 4, entregas y O1)

Se utilizó Gemini (Google) como herramienta de apoyo en las distintas tareas del proyecto:

- **Convenciones y legalidad** ([#6](https://github.com/RAnteloR/p2-coruna-corre/issues/6)): apoyo en la estructuración de `docs/convenciones.md`, la sección legal del README y las funciones iniciales de `src/proteccion.py`.
- **Lista de inscritos y cruce** ([#8](https://github.com/RAnteloR/p2-coruna-corre/issues/8)): apoyo en la programación y depuración de `src/inscritos.py`, `src/cruce.py` y sus tests.
- **Meteorología, O1** ([#14](https://github.com/RAnteloR/p2-coruna-corre/issues/14)): apoyo en la integración de Open-Meteo (`src/meteorologia.py`) y en el análisis del notebook `D_04_opcional_meteorologia.ipynb`.
- **Preguntas 3 y 4** ([#18](https://github.com/RAnteloR/p2-coruna-corre/issues/18)): apoyo en el cálculo de métricas y en la generación de las gráficas de `D_02_analisis_p3_p4.ipynb`.
- **Entregas por destinatario** ([#19](https://github.com/RAnteloR/p2-coruna-corre/issues/19)): apoyo en la programación y depuración de las entregas en `src/proteccion.py`, el cálculo del $k$-anonimato y sus tests.
- **Revisión de pull requests**: apoyo en la revisión de código, depuración de pruebas y redacción de comentarios.

