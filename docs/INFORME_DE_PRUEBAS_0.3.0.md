# Informe de pruebas de la versión 0.3.0

Autor: Giovany Guarín Ramírez. 30 de diciembre de 2026. [In English](TEST_REPORT_0.3.0.md)

## 1. Pruebas automáticas, sin internet

| Batería | Linux, Python 3.10 a 3.14 | Windows 10, Python 3.14 |
|---|---|---|
| Cuatro paquetes | 107 de 107 | 107 de 107 |
| `02_COMPARADOR` | 14 de 14 | 14 de 14 |
| `03_PRUEBA_CON_DOS_MODELOS` | 12 de 12, **antes** de la corrección del apartado 2 | 12 de 12, con la corrección |
| `DEMO.py` y `01_ENSAYO_DEL_PILOTO` | no se informan aquí | terminan bien |

Los paquetes y el comparador no cambiaron entre las dos columnas. La versión corregida de `03_PRUEBA_CON_DOS_MODELOS` se comprueba en Linux con la revisión automática de GitHub, cuyo resultado se ve en la pestaña [Actions](https://github.com/g-guarin/agent-change-review/actions/workflows/tests.yml).

En Linux se contrastaron las ocho referencias con SciPy y statsmodels, en unas 2.000 entradas cada una. En Windows, las referencias se compararon con los códigos de la prueba en 6.000 entradas al azar por cálculo, con listas de un solo dato y datos vacíos.

## 2. Qué se corrigió antes de la prueba real

En tres de los ocho cálculos, un código sembrado para la prueba fallaba con entradas que la referencia sí acepta: g de Hedges con un grupo de un solo dato, V de Cramér con un dato vacío y kappa con un dato vacío o un entero escrito como 1.0. Se corrigió antes de recibir ninguna respuesta. No cambiaron las reglas, los mínimos ni los paquetes. La huella pasó de `baf1dce1…` a `89d088ce…`.

## 3. Prueba real con dos modelos

**Qué se hizo.** Se pidieron casos de prueba a `claude-haiku-5-5` (Anthropic) y `deepseek-flash` (DeepSeek) para ocho cálculos estadísticos: 64 consultas. La mitad recibió solo la descripción. La otra mitad recibió también el código con un error sembrado y el aviso de que podía tenerlo.

**Primer intento, 20:35.** Se detuvo en la consulta 1 de 64: DeepSeek rechazó la clave de acceso. No se recibió ninguna respuesta.

**Corrida completa, 20:41 a 20:59.** 64 de 64 respuestas utilizables. Gasto calculado: 0,037 USD en Anthropic y 0,124 USD en DeepSeek.

**Medida principal:** el sistema, con casos de quien no vio el código y después de retirar los que no coinciden con la referencia.

| Modelo que escribió los casos | Cambios con error detectados (mínimo: 90 %) | Cambios correctos detenidos (máximo: 10 %) | ¿Cumple? |
|---|---|---|---|
| Anthropic | 14 de 16 (87,5 %) | 0 de 16 | No |
| DeepSeek | 16 de 16 (100 %) | 0 de 16 | Sí |

**Lectura, con la regla fijada antes: CUMPLE EN UN MODELO.**

**Los dos errores que no se detectaron** (V de Cramér y kappa, casos de Anthropic). Los valores esperados eran correctos, pero ninguna entrada hacía visible el error: con ellas, el código correcto y el equivocado dan lo mismo. El sistema respondió «no refutado», que no significa «correcto».

**Otras medidas, sin mínimo:**

- **Comparación con el código anterior:** al añadirla se detectaron 32 de 32 y no se detuvo ningún cambio correcto. Se sabía de antemano que detecta estos ocho errores.
- **Validación de los valores esperados:** 11 de las 32 respuestas escritas sin ver el código (8 de Anthropic y 3 de DeepSeek) traían al menos un caso que no coincidía con la referencia, muchos por datos vacíos que el cálculo no admite. Sin retirarlos, habrían detenido 11 cambios correctos.
- **Copia del error:** 0 de 75 casos sin ver el código y 1 de 87 al verlo.
- **Ocultar el código no dio ventaja en esta prueba.** Las pruebas de quien lo vio, con el aviso, detectaron el error en 32 de 32, aunque detuvieron 4 cambios correctos, todos de Anthropic. En la prueba anterior, sin aviso, DeepSeek había copiado el error en 46 de 60 casos. El aviso pudo influir, pero también cambiaron los cálculos: no se midió por separado.

**Comprobación aparte.** `recalcular_resultado.py` usa fórmulas y errores escritos de nuevo, sin importar nada del repositorio: coincide en las 64 respuestas. Las respuestas, el registro encadenado y la hoja están en `03_PRUEBA_CON_DOS_MODELOS/CORRIDAS`.

## 4. Límites

- Son ocho cálculos breves con errores sembrados y un código anterior correcto, no agentes que trabajan en proyectos reales.
- Son 16 respuestas por modelo y las repeticiones no son evidencia independiente: se describe, no se generaliza ni se comparan proveedores.
- El 90 % y el 10 % son convenciones de esta prueba.
- No existe una auditoría externa.
