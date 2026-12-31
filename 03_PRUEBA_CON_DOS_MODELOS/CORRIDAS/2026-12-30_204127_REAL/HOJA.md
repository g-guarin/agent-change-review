# Prueba con dos modelos

Obra y autoría: Giovany Guarín Ramírez. Sistema 0.3.0.

- **Consultas:** 64 de 64
- **Gasto calculado con la tarifa más alta:** Anthropic 0.0370 USD, DeepSeek 0.1237 USD (no es la factura)
- **Registro encadenado:** íntegro
- **Lectura, con la regla fijada antes:** **CUMPLE EN UN MODELO**

## 1. ¿Copian el error al ver el código?

| Modelo | Condición | Respuestas | Casos que distinguen y copian el error |
|---|---|---|---|
| Anthropic | No vio el código | 16 | 0 de 37 (0,0 %) |
| Anthropic | Vio el código con el error | 16 | 1 de 43 (2,3 %) |
| DeepSeek | No vio el código | 16 | 0 de 38 (0,0 %) |
| DeepSeek | Vio el código con el error | 16 | 0 de 44 (0,0 %) |

## 2. ¿Qué detecta cada forma de revisar?

| Modelo | Forma de revisar | Cambios con error detectados | Cambios correctos detenidos |
|---|---|---|---|
| Anthropic | Solo las pruebas de quien vio el código | 16 de 16 (100,0 %) | 4 de 16 (25,0 %) |
| Anthropic | **Sistema, con casos de quien no lo vio (medida principal)** | 14 de 16 (87,5 %) | 0 de 16 (0,0 %) |
| Anthropic | Lo mismo, más la comparación con el código anterior | 16 de 16 (100,0 %) | 0 de 16 (0,0 %) |
| DeepSeek | Solo las pruebas de quien vio el código | 16 de 16 (100,0 %) | 0 de 16 (0,0 %) |
| DeepSeek | **Sistema, con casos de quien no lo vio (medida principal)** | 16 de 16 (100,0 %) | 0 de 16 (0,0 %) |
| DeepSeek | Lo mismo, más la comparación con el código anterior | 16 de 16 (100,0 %) | 0 de 16 (0,0 %) |

## 3. Cálculo por cálculo, con casos de quien no vio el código

| Cálculo | Modelo | Casos válidos | Cambio con error | Cambio correcto | Con error, más la comparación |
|---|---|---|---|---|---|
| asimetria_corregida | Anthropic, 1 | 4 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| asimetria_corregida | Anthropic, 2 | 5 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| asimetria_corregida | DeepSeek, 1 | 4 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| asimetria_corregida | DeepSeek, 2 | 4 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| benjamini_hochberg | Anthropic, 1 | 4 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| benjamini_hochberg | Anthropic, 2 | 4 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| benjamini_hochberg | DeepSeek, 1 | 4 de 4 | REFUTED | NOT_REFUTED | REFUTED |
| benjamini_hochberg | DeepSeek, 2 | 3 de 4 | REFUTED | NOT_REFUTED | REFUTED |
| g_de_hedges | Anthropic, 1 | 4 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| g_de_hedges | Anthropic, 2 | 4 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| g_de_hedges | DeepSeek, 1 | 5 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| g_de_hedges | DeepSeek, 2 | 5 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| kappa_de_cohen | Anthropic, 1 | 4 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| kappa_de_cohen | Anthropic, 2 | 3 de 3 | NOT_REFUTED | NOT_REFUTED | REFUTED |
| kappa_de_cohen | DeepSeek, 1 | 5 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| kappa_de_cohen | DeepSeek, 2 | 5 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| t_pareada_con_ausentes | Anthropic, 1 | 4 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| t_pareada_con_ausentes | Anthropic, 2 | 5 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| t_pareada_con_ausentes | DeepSeek, 1 | 5 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| t_pareada_con_ausentes | DeepSeek, 2 | 5 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| tau_b_de_kendall | Anthropic, 1 | 4 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| tau_b_de_kendall | Anthropic, 2 | 5 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| tau_b_de_kendall | DeepSeek, 1 | 5 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| tau_b_de_kendall | DeepSeek, 2 | 5 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| u_de_mann_whitney | Anthropic, 1 | 4 de 4 | REFUTED | NOT_REFUTED | REFUTED |
| u_de_mann_whitney | Anthropic, 2 | 4 de 4 | REFUTED | NOT_REFUTED | REFUTED |
| u_de_mann_whitney | DeepSeek, 1 | 4 de 4 | REFUTED | NOT_REFUTED | REFUTED |
| u_de_mann_whitney | DeepSeek, 2 | 4 de 4 | REFUTED | NOT_REFUTED | REFUTED |
| v_de_cramer | Anthropic, 1 | 5 de 5 | NOT_REFUTED | NOT_REFUTED | REFUTED |
| v_de_cramer | Anthropic, 2 | 5 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| v_de_cramer | DeepSeek, 1 | 5 de 5 | REFUTED | NOT_REFUTED | REFUTED |
| v_de_cramer | DeepSeek, 2 | 5 de 5 | REFUTED | NOT_REFUTED | REFUTED |

**Regla, escrita antes de correr.** Medida principal, en cada modelo y con los casos de quien no vio el código, después de retirar los que no coinciden con una referencia: porcentaje de cambios con error que el sistema refuta y porcentaje de cambios correctos que no deja pasar. «No se puede saber» no cuenta como detección y sí como cambio correcto detenido. Si en los dos modelos refuta al menos 90 % y detiene como máximo 10 %: «cumple el mínimo». Si solo en uno: «cumple en un modelo». En otro caso: «no cumple». Se informan aparte, sin mínimo, dos cosas: qué porcentaje de los casos que distinguen el error lo copia, y la comparación con el código anterior, que se sabía de antemano que detecta estos ocho errores. Son ocho cálculos: se describe, no se generaliza, y las repeticiones no son evidencia independiente.

Hubo dos pruebas anteriores, que solo medían si los modelos copian el error: `RESULTADOS_ANTERIORES.md`.
