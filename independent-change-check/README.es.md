# independent-change-check

Intenta refutar un cambio de código con pruebas escritas por otro, y mira si dañó lo que funcionaba.

Autor: Giovany Guarín Ramírez. Apache-2.0. Versión 0.3.0, borrador. [In English](README.md)

## Qué hace

- Recibe el código de antes y de después del cambio, y un archivo de casos: entrada, resultado esperado y quién los escribió.
- Corre cada caso dos veces, en un proceso aparte y sobre una copia.
- Responde «no refutado», «refutado» (con el caso, para que cualquiera lo repita) o «no se puede saber».
- Encuentra el código en la carpeta misma o dentro de `src/`. Si está en las dos, o el cambio lo pasa de una a otra, no se puede saber.
- Tampoco se puede saber si el cambio trae un archivo que ocupa el lugar de una biblioteca (un `statistics.py` o un `pandas/` propio) o código compilado que Python usa sin mirar su fuente o que no dice lo mismo que ella.
- Compara tablas de pandas como `{columna: [valores]}`. Si una función recibe tablas u otros objetos, quien escribe los casos añade un adaptador: un pequeño programa que arma la tabla y convierte la respuesta en datos simples. Se guarda fuera del proyecto y tiene que usar alguna función suya.
- No se puede saber si los casos los escribió el autor del cambio o alguien que lo vio, si no hay casos sanos, si un caso no era sano antes, si las respuestas varían o si el código es muy lento.
- Si el cambio no debía alterar resultados, quien escribe los casos puede describir qué recibe la función (`unchanged`). La herramienta hace 200 entradas con esa descripción y compara el código de antes y el de después. Una diferencia da «refutado», con la entrada que la muestra. Si el código anterior responde menos de 50, no se puede saber. No se usa cuando el cambio sí debía alterar resultados.
- `validate` contrasta cada valor esperado con una referencia independiente y retira los que no coinciden. Cuántos se retiraron aparece en el resultado y en la hoja; si son más que los que quedan, no se puede saber.

## Qué no hace

- Comparar con el código anterior no muestra un error que ya estaba, ni qué pasa con entradas que ese código no aceptaba.
- No inventa los casos: los recibe.
- Otras formas de organizar un proyecto, el código que hay que compilar y los valores ausentes (NaN) en la respuesta necesitan un adaptador.
- No compara los nombres de las filas de una tabla; con un adaptador se puede.
- El código compilado que se guarda en `__pycache__` solo se compara con su fuente para la versión de Python que corre la prueba.
- El cambio corre en el mismo proceso que el adaptador: podría alterar una biblioteca que el adaptador use.
- El código que se prueba corre con los mismos permisos que esta herramienta: podría encontrar el archivo de casos y copiar las respuestas esperadas. Guarde ese archivo donde el agente no trabaje, y mire todo cambio que abra archivos sin necesidad.
- Un código que note que lo están probando puede responder bien aquí y mal en otra parte: la copia que se prueba no lleva `.git` ni `__pycache__`. Se nota si hay más de una respuesta para un caso; una sola respuesta falsa bien hecha, no.
- Los casos de una corrida comparten proceso: si uno solo sirve porque otro corrió antes, puede no notarse.
- Una clave `1` y una clave `"1"` se ven iguales; una lista y una tupla, también.
- «No refutado» no quiere decir correcto.
- Quién escribió los casos se declara; no se demuestra.
- No es una jaula: no corra código de alguien que quiera hacer daño.

El comando y los ejemplos están en `README.md`.
