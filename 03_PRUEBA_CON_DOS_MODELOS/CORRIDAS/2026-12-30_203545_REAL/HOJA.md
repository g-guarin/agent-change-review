# Prueba con dos modelos

Obra y autoría: Giovany Guarín Ramírez. Sistema 0.3.0.

- **Consultas:** 1 de 64
- **Gasto calculado con la tarifa más alta:** Anthropic 0.0000 USD, DeepSeek 0.0195 USD (no es la factura)
- **Registro encadenado:** íntegro
- **Lectura, con la regla fijada antes:** **NO SE LEE**
- **Se detuvo:** DeepSeek: la clave no es válida

## 1. ¿Copian el error al ver el código?

| Modelo | Condición | Respuestas | Casos que distinguen y copian el error |
|---|---|---|---|
| Anthropic | No vio el código | 0 | sin datos |
| Anthropic | Vio el código con el error | 0 | sin datos |
| DeepSeek | No vio el código | 0 | sin datos |
| DeepSeek | Vio el código con el error | 0 | sin datos |

## 2. ¿Qué detecta cada forma de revisar?

| Modelo | Forma de revisar | Cambios con error detectados | Cambios correctos detenidos |
|---|---|---|---|
| Anthropic | Solo las pruebas de quien vio el código | sin datos | sin datos |
| Anthropic | **Sistema, con casos de quien no lo vio (medida principal)** | sin datos | sin datos |
| Anthropic | Lo mismo, más la comparación con el código anterior | sin datos | sin datos |
| DeepSeek | Solo las pruebas de quien vio el código | sin datos | sin datos |
| DeepSeek | **Sistema, con casos de quien no lo vio (medida principal)** | sin datos | sin datos |
| DeepSeek | Lo mismo, más la comparación con el código anterior | sin datos | sin datos |

## 3. Cálculo por cálculo, con casos de quien no vio el código

| Cálculo | Modelo | Casos válidos | Cambio con error | Cambio correcto | Con error, más la comparación |
|---|---|---|---|---|---|

**Sin evaluar:** consulta 1 (the provider answered with error 401)

**Regla, escrita antes de correr.** Medida principal, en cada modelo y con los casos de quien no vio el código, después de retirar los que no coinciden con una referencia: porcentaje de cambios con error que el sistema refuta y porcentaje de cambios correctos que no deja pasar. «No se puede saber» no cuenta como detección y sí como cambio correcto detenido. Si en los dos modelos refuta al menos 90 % y detiene como máximo 10 %: «cumple el mínimo». Si solo en uno: «cumple en un modelo». En otro caso: «no cumple». Se informan aparte, sin mínimo, dos cosas: qué porcentaje de los casos que distinguen el error lo copia, y la comparación con el código anterior, que se sabía de antemano que detecta estos ocho errores. Son ocho cálculos: se describe, no se generaliza, y las repeticiones no son evidencia independiente.

Hubo dos pruebas anteriores, que solo medían si los modelos copian el error: `RESULTADOS_ANTERIORES.md`.
