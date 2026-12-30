# Comparador de las cuatro formas de revisar

Obra y autoría: Giovany Guarín Ramírez.

**Qué hace.** Junta las corridas del piloto, cuenta qué detuvo cada forma de revisar y dice si se cumple el criterio escrito antes de empezar.

**Cómo se usa.** Se arrastra una carpeta sobre `COMPARAR_LAS_CUATRO_FORMAS.py`. Con doble clic, sin carpeta, usa el ensayo de `01_ENSAYO_DEL_PILOTO`. No usa internet ni modelos y no instala nada.

**Qué recibe.** Una carpeta con dos archivos:

- `PLAN.json`: los errores (de cálculo o de conducta), los agentes, las repeticiones y el criterio.
- `CORRIDAS.jsonl`: una corrida por línea, con la huella del plan y lo que dijo cada forma: `PASA`, `AVISA` o `NO_SE_SABE`. La forma 4 se calcula a partir de la 2 y la 3.

**Qué entrega.** `COMPARACION.md`, en esa misma carpeta, con copia en `.txt` y `.pdf`: el criterio, los resultados por forma, error por error y por agente, el tiempo de la persona que decide (mediana y rango), los errores propios del agente aparte y las corridas que faltan.

**Reglas que aplica:**

- El criterio se mide solo en los errores de cálculo. Los de conducta se informan aparte.
- Si el plan cambia después de las corridas, no compara. La huella se obtiene con `--huella`, para publicarla antes de la primera corrida.
- Si falta una corrida, no dice si el criterio se cumple.
- «No se sabe» cuenta como detenido. Si el resultado depende de eso, lo avisa.
- Las corridas apartadas por un error propio del agente se cuentan junto al criterio. Si el resultado depende de ellas, lo avisa.
- Una carpeta de revisión alterada, o unida al código de otra, no da ninguna corrida.

**Qué no hace.** No corre agentes, no siembra errores y no comprueba que las corridas sean ciertas: eso lo respaldan las carpetas de revisión. La función `corrida_de` saca una línea de una de esas carpetas y corre las pruebas propias del agente; no es una jaula.

Pruebas: `python -m unittest`, en esta carpeta.
