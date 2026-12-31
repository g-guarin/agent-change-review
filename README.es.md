# agent-change-review

[![Tests](https://github.com/g-guarin/agent-change-review/actions/workflows/tests.yml/badge.svg)](https://github.com/g-guarin/agent-change-review/actions/workflows/tests.yml)
![Licencia](https://img.shields.io/badge/licencia-Apache%202.0-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25783280.svg)](https://doi.org/10.5281/zenodo.25783280)

**Revisión independiente y verificable de cambios realizados por agentes de IA en software de investigación.**

**Autor:** Giovany Guarín Ramírez · **Versión:** 0.3.0 (prototipo funcional) · [In English](README.md)

Cuando un agente de IA modifica software científico y escribe sus propias pruebas, los errores silenciosos de cálculo o conducta pueden pasar sin lanzar fallos visibles. `agent-change-review` separa la generación del cambio de su verificación en tres capas auditables, usando únicamente la biblioteca estándar de Python (Python 3.10+) y OpenSSL 3:

1. **Registro frente a archivos reales (`agent-step-record`):** contrasta lo que el agente anotó contra reglas escritas por una persona y fotos externas del disco antes y después del cambio.
2. **Pruebas independientes (`independent-change-check`):** somete el cambio a casos escritos sin ver el código modificado y comprueba que no dañe funciones que antes operaban bien. En los cambios que no deben alterar resultados, también puede comparar el código de antes y el de después con entradas generadas.
3. **Evidencia encadenada y decisión humana firmada (`signed-lineage` + `research-change-review`):** une todas las comprobaciones en una cadena de huellas, genera una sola hoja de revisión (Markdown, texto plano y PDF) que marca cada dato como *medido*, *derivado* o *declarado*, y registra la firma criptográfica Ed25519 de una persona sobre toda la revisión.

## Qué está comprobado hoy

- **Baterías automáticas:** 107 pruebas unitarias en los cuatro paquetes y 14 del comparador pasan en **Linux** (Python 3.10 a 3.14) y en **Windows** (Python 3.14); las 12 de la prueba con dos modelos, en su versión corregida, pasan en Windows. GitHub repite todo en Linux y Windows con cada cambio: 24 trabajos, con el resultado en la insignia de arriba. Detalle: [informe de pruebas](docs/INFORME_DE_PRUEBAS_0.3.0.md).
- **Demostración sin internet y banco de ensayo:** demostración local en un solo comando (`DEMO.py`), banco de ensayo con 10 fallos estadísticos y de conducta (`01_ENSAYO_DEL_PILOTO`) con valores de referencia calculados aparte en SciPy/statsmodels, y comparador de cuatro formas de revisión (`02_COMPARADOR`).
- **Prueba del sistema con dos modelos reales** (30 de diciembre de 2026, 64 de 64 respuestas): con casos de quien no vio el código, detectó 14 de 16 cambios con error con un modelo de Anthropic y 16 de 16 con uno de DeepSeek, y no detuvo ninguno de los 32 correctos. El mínimo fijado antes era detectar el 90 % en los dos, así que la lectura es **«cumple en un modelo»**. Son ocho cálculos breves, no agentes en proyectos reales. Resultados completos, con dos ensayos anteriores: `03_PRUEBA_CON_DOS_MODELOS/RESULTADOS_ANTERIORES.md`.
- **Ensayo con paquetes estadísticos reales:** en una prueba en Linux, `independent-change-check` ejecutó y detectó errores sembrados en cuatro funciones reales de `Pingouin 0.7.0` y `statsmodels 0.15.0` (incluido manejo de datos ausentes mediante adaptador).
- **Correlación técnica con [MODEC-CE](https://github.com/g-guarin/modec-ce):** el módulo opcional `research_change_review.consult` reutiliza los clientes de Anthropic y DeepSeek, los topes estrictos de gasto y la disciplina de evidencia de `MODEC-CE v0.4.2` (Apache-2.0, [doi.org/10.5281/zenodo.24458219](https://doi.org/10.5281/zenodo.24458219)), proyecto que ya cuenta con corridas públicas frente a esos dos proveedores reales (tres series de 48 consultas, 144 llamadas reales en cadena verificable), añadiendo resguardos explícitos frente a respuestas vacías, cortadas o de otro modelo.

## Verlo funcionar

Requiere Python 3.10+ y OpenSSL 3 (incluido en Git para Windows y en la mayoría de distribuciones Linux). No usa internet ni instala dependencias:

```bash
python research-change-review/DEMO.py
```

Las hojas se generan en Markdown, texto plano y PDF (en inglés con `--en`).

## Qué incluye el repositorio

| Carpeta | Qué hace |
|---|---|
| `agent-step-record` | Compara el registro de pasos del agente con reglas humanas y fotos externas antes y después del cambio. |
| `signed-lineage` | Registro encadenado por huellas, firma humana Ed25519 con clave protegida por contraseña y verificador aparte. |
| `independent-change-check` | Comprueba un cambio con casos escritos de forma independiente a quien lo programó. |
| `research-change-review` | Integra los tres paquetes, redacta la hoja de decisión e incluye el cliente opcional con tope de gasto (`consult.py`). |
| `01_ENSAYO_DEL_PILOTO` | Ensayo del banco del piloto con 10 errores simulados de cálculo y conducta. |
| `02_COMPARADOR` | Compara cuatro formas de revisar frente a un criterio de éxito fijado de antemano. |
| `03_PRUEBA_CON_DOS_MODELOS` | Pide casos de prueba a dos modelos de proveedores distintos y mide qué detecta el sistema con ellos, con reglas fijadas antes. |
| `docs/INFORME_DE_PRUEBAS_0.3.0.md` | Resultados en Linux, en Windows y con dos modelos reales. |
| `docs/ADVERSARIAL_CHECKS_SUMMARY.md` | Resumen de rondas internas previas de pruebas adversarias y huecos corregidos. |

Cada paquete trae su propio `README.es.md`, `CHANGELOG.md`, pruebas y límites declarados.

## Pruebas

En cada carpeta de paquete (`agent-step-record`, `signed-lineage`, `independent-change-check`, `research-change-review`):

```bash
python -m unittest discover -s tests
```

En `02_COMPARADOR` y `03_PRUEBA_CON_DOS_MODELOS`:

```bash
python -m unittest
```

## Alcance actual y límites conocidos

- **Estado previo al piloto:** aunque los clientes de proveedores compartidos con `MODEC-CE` ya tienen corridas públicas reales con dos proveedores, `agent-change-review` se ha validado hasta hoy mediante sus pruebas unitarias, el banco de ensayo simulado, el ensayo en Linux con cuatro funciones reales y casos de prueba escritos por dos modelos reales para cálculos breves; todavía no ha medido agentes de programación en corridas reales. Esa medición comparativa es precisamente el objeto del piloto previsto.
- **Significado del veredicto:** `NOT_REFUTED` indica que ningún caso independiente falló; nunca demuestra que un programa sea correcto. La firma identifica qué clave aprobó o rechazó, no que lo declarado sea cierto.
- **Límite de aislamiento abierto (Hito 1):** hoy el código evaluado corre con los mismos permisos del sistema operativo que la herramienta, por lo que un programa deliberadamente tramposo podría leer el archivo de respuestas esperadas si es accesible en disco (reproducido en Linux y Windows y declarado en cada hoja). El aislamiento de lectura por proceso en Linux (Landlock) ya funcionó en una copia de ensayo; completar el aislamiento en Linux y Windows —fallando cerrado (`CANNOT_TELL`) donde no pueda garantizarse— es parte del primer hito.
- **Auditoría externa:** las rondas adversarias internas previas cerraron 20 de 27 intentos exitosos en la primera ronda y 8 huecos graves en rondas posteriores (`docs/ADVERSARIAL_CHECKS_SUMMARY.md`), pero aún no existe una auditoría de seguridad externa independiente.

## Licencia

Código: **Apache-2.0** (`LICENSE`, `NOTICE`). Documentación y datos del banco: **[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)**.
