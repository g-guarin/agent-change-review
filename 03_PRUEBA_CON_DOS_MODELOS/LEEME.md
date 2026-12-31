# Prueba con dos modelos

**Resultado (30 de diciembre de 2026): COMPLETA, 64 de 64. «Cumple en un modelo».** Está en `CORRIDAS/2026-12-30_204127_REAL/HOJA.md` y se explica en `../docs/INFORME_DE_PRUEBAS_0.3.0.md`.

Obra y autoría: Giovany Guarín Ramírez.

**Qué hace.** Pide casos de prueba a dos modelos de proveedores distintos, los pasa por el sistema y responde dos preguntas:

1. ¿Copian un error cuando ven el código que lo tiene?
2. ¿El sistema detecta los cambios con error y deja pasar los correctos, con los casos que esos modelos escriben?

**Cómo se usa.** Doble clic en `PROBAR_CON_DOS_MODELOS.py`. Primero hace un ensayo sin internet. La prueba real pide escribir APROBADA y pegar dos claves en una ventana; tiene un tope de gasto por proveedor (Anthropic 0,40 USD y DeepSeek 0,80). Con `--ensayo` solo ensaya; con `--huella` muestra la huella de la prueba; con `--revisar CARPETA` vuelve a revisar unas respuestas guardadas, sin internet.

**Con qué.** Ocho cálculos: Benjamini y Hochberg, kappa de Cohen, t pareada con datos ausentes, g de Hedges, tau-b de Kendall, V de Cramér, U de Mann-Whitney y asimetría corregida. Cada uno tiene el código anterior, un cambio con error, un cambio correcto y una referencia escrita por otra vía. Son 64 consultas: ocho cálculos, dos modelos, dos condiciones y dos repeticiones, en un orden al azar con semilla fija.

**Las dos condiciones.** Quien escribe los casos solo recibe la descripción, o recibe además el código con el error y el aviso de que puede tenerlo. En ambas se le pide seguir la descripción.

| Forma de revisar | Qué hace |
|---|---|
| Solo las pruebas de quien vio el código | Lo que ocurre cuando un agente prueba su propio cambio |
| Sistema, con casos de quien no lo vio | `independent-change-check` retira los casos cuyo valor esperado no coincide con la referencia y revisa los dos cambios. **Medida principal** |
| Lo mismo, más la comparación con el código anterior | Añade 200 entradas generadas a partir de lo que la función recibe |

**Regla, fijada antes de correr.** Cumple el mínimo si, en los dos modelos, el sistema refuta al menos el 90 % de los cambios con error y detiene como máximo el 10 % de los correctos. «No se puede saber» no cuenta como detección y sí como cambio correcto detenido. Se lee solo si hay al menos 60 de 64 respuestas evaluadas y una de dos en cada combinación. Una corrida completa no se repite.

**Qué entrega.** Una carpeta en `RESULTADOS` con `HOJA.md`, `VEREDICTO.txt`, las respuestas y `registro.jsonl`, encadenado con `signed-lineage`. El registro empieza con la huella de la prueba y la regla.

**Límites:**

- Son ocho cálculos breves con errores sembrados, no agentes que trabajan en un proyecto. Las repeticiones no son evidencia independiente.
- Supone que el código anterior era correcto y que el cambio no debía alterar resultados.
- Se sabía de antemano que la comparación con el código anterior detecta estos ocho errores. Por eso se informa aparte y no entra en la medida principal.
- Un error no se nota con cualquier dato: con entradas al azar, entre el 26 % (V de Cramér) y el 94 % (asimetría) de las veces.
- El 90 % y el 10 % son convenciones para esta prueba, no pruebas estadísticas.
- El gasto se calcula con la tarifa más alta de MODEC-CE; no es la factura.

**Claves.** Viven solo en la memoria, cada una va solo a su proveedor y al final se busca que no hayan quedado en ningún archivo.

**Terceros.** `modec_ce.zip` contiene el paquete de MODEC-CE 0.4.2, sin cambios, con su licencia. Los clientes de los proveedores son suyos. `comprobar_referencias.py` contrasta los ocho cálculos con SciPy y statsmodels.

`recalcular_resultado.py CARPETA` recalcula una corrida con fórmulas escritas aparte. Pruebas, sin internet: `python -m unittest`, en esta carpeta. Las pruebas anteriores con modelos están en `RESULTADOS_ANTERIORES.md`.
