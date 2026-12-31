# Resultados de las pruebas con modelos

Obra y autoría: Giovany Guarín Ramírez. Las tres se hicieron el 30 de diciembre de 2026 con `claude-haiku-5-5` (Anthropic) y `deepseek-flash` (DeepSeek). La primera y la segunda medían si un modelo copia el error al ver el código y no pasaban por el sistema. La tercera sí lo pone a prueba.

## Primera: 23 de 24 respuestas utilizables

Cuatro cálculos, una repetición y la fórmula completa en todas las peticiones. Una respuesta llegó sin texto, así que quedó incompleta según su propia regla. De 115 resultados esperados, 114 fueron correctos. Ocultar el código no dio ventaja.

## Segunda: 80 de 80 respuestas

Cinco cálculos (d de Cohen, t de Welch, alfa de Cronbach, ajuste de Holm y correlación de Spearman), cuatro repeticiones y solo una descripción breve. La mitad de las peticiones mostraba además el código con el error, sin avisar que podía tenerlo.

| Modelo | Condición | Copian el error, de los casos que lo distinguen |
|---|---|---|
| Anthropic | No vio el código | 0 de 64 |
| Anthropic | Vio el código | 3 de 62 (4,8 %) |
| DeepSeek | No vio el código | 0 de 65 |
| DeepSeek | Vio el código | 46 de 60 (76,7 %) |

La regla, fijada antes, pedía una diferencia de 10 puntos en los dos modelos. Lectura: **sin diferencia clara**. El efecto fue grande en un modelo y pequeño en el otro. Como la petición no decía si seguir la descripción o el código, la causa no se puede separar.

## Análisis posterior de la segunda, con el sistema

Exploratorio: se decidió después de conocer el resultado. Las 80 respuestas se pasaron por la versión 0.3.0. Cada una se usó para revisar un cambio con error y uno correcto; el código anterior era correcto. En las dos filas de quien vio el código se simuló que no lo declaraba: si se declara, el sistema nunca lo aprueba.

| Casos escritos por | Cambios con error que aprueban las solas pruebas del modelo | Cambios con error refutados por el sistema | Lo mismo, más la comparación con el código anterior | Cambios correctos detenidos |
|---|---|---|---|---|
| Anthropic, sin ver el código | 0 de 20 | 20 de 20 | 20 de 20 | 0 de 20 |
| DeepSeek, sin ver el código | 0 de 20 | 20 de 20 | 20 de 20 | 0 de 20 |
| Anthropic, viendo el código | 1 de 20 | 19 de 20 | 20 de 20 | 1 de 20 |
| DeepSeek, viendo el código | 15 de 20 | 5 de 20 | 16 de 20 | 12 de 20 |

En la última fila, los 4 cambios con error que no se refutan quedan en «no se puede saber»: no hubo ningún caso válido. Aquí la separación mínima para distinguir un error fue de 0,002, no de 0,02; con ella, los casos copiados son 0 de 69, 3 de 69, 0 de 73 y 52 de 68.

## Tercera: el sistema, 64 de 64 respuestas

Es la prueba de esta carpeta. Ocho cálculos distintos de los de la segunda y reglas fijadas antes (huella `89d088ce…`). A quien vio el código se le avisó que podía tener un error.

Hubo un primer intento a las 20:35: se detuvo en la consulta 1 porque DeepSeek rechazó la clave. No se recibió ninguna respuesta. Se conserva en `CORRIDAS/2026-12-30_203545_REAL`.

| Casos escritos sin ver el código por | Cambios con error detectados | Cambios correctos detenidos |
|---|---|---|
| Anthropic | 14 de 16 (87,5 %) | 0 de 16 |
| DeepSeek | 16 de 16 (100 %) | 0 de 16 |

La regla pedía detectar al menos el 90 % y detener como máximo el 10 %, en los dos modelos. Lectura: **cumple en un modelo**. Con la comparación con el código anterior fueron 32 de 32; se sabía de antemano que detecta estos ocho errores.

Copiaron el error 0 de 75 casos sin ver el código y 1 de 87 al verlo. En esta prueba, ocultar el código no dio ventaja. Explicación y límites: `../docs/INFORME_DE_PRUEBAS_0.3.0.md`.
