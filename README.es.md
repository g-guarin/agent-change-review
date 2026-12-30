# agent-change-review

Revisión de un cambio que un agente de IA hizo en software de investigación: registro verificable, pruebas escritas por otro y decisión firmada de una persona.

Autor: Giovany Guarín Ramírez. Versión 0.2.8, borrador. [In English](README.md)

Es un prototipo que funciona. Se ha probado solo con datos simulados; no ha medido agentes reales y no demuestra que un programa sea correcto. Un programa escrito para engañar puede pasar esta revisión, porque el código revisado puede leer el archivo de casos. No es una barrera de seguridad.

## Verlo funcionar

Python 3.10 o posterior y OpenSSL 3 (viene con Git para Windows y con casi todos los Linux). Sin internet y sin instalar nada. Las hojas que escribe salen en Markdown, texto simple y PDF.

```
python research-change-review/DEMO.py
```

## Qué hay

| Carpeta | Qué es |
|---|---|
| `agent-step-record` | Compara el registro que un agente hizo de sus pasos con unas reglas y con los archivos. |
| `signed-lineage` | Registro encadenado, decisión firmada de una persona sobre él y verificador aparte. |
| `independent-change-check` | Comprueba un cambio con pruebas escritas por alguien distinto de su autor. |
| `research-change-review` | Une las tres y escribe una hoja para quien decide. Lleva copia de ellas. |
| `01_ENSAYO_DEL_PILOTO` | Ensayo del piloto con errores simulados. |
| `02_COMPARADOR` | Compara cuatro formas de revisar y dice si se cumple el criterio escrito de antemano. |

Cada paquete tiene su propio README, con sus límites, y su propia versión.

## Pruebas

En cada paquete: `python -m unittest discover -s tests`. En `02_COMPARADOR`: `python -m unittest`.

## Licencia

Código y los cuatro paquetes, con su documentación: Apache-2.0 (`LICENSE`). Los demás documentos y los datos de `01_ENSAYO_DEL_PILOTO`: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es). Detalle en `NOTICE`.
