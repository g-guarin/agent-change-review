# research-change-review

Revisa el cambio que un agente de IA hizo en software de investigación: registro verificable, pruebas de otro y decisión firmada de una persona.

Autor: Giovany Guarín Ramírez. Apache-2.0. Versión 0.3.0, borrador. [In English](README.md)

## Verla funcionar

Doble clic en `DEMO.py` (Python 3.10 o posterior y OpenSSL 3; sin internet).

En Windows avisa si el OpenSSL en uso es anterior a la referencia de su rama (3.5.10, 4.0.4 o 4.1.1, publicadas el 2026-12-01) o si su rama no está entre ellas: actualícelo antes de firmar. En Linux muestra la versión y no la compara, porque las distribuciones corrigen fallas sin cambiar el número. Es solo un aviso: no bloquea nada, no cambia ningún resultado y no usa internet.

Un agente simulado «simplifica» la d de Cohen. Sus propias pruebas pasan, porque los dos grupos tienen siempre el mismo tamaño. Los casos escritos por otro, con grupos de distinto tamaño, encuentran que el resultado cambió. Usted decide, la decisión se firma, y una copia alterada del registro se nota.

## Qué hace

1. Compara el registro del agente con las reglas y con los archivos.
2. Comprueba el cambio con pruebas escritas por otro.
3. Encadena las dos respuestas, y una persona firma sobre ellas.
4. Muestra cómo se llegó al cambio, si se anotó: modelo, versión, instrucciones, supuestos, límites y lo que se descartó. Cada respuesta nombra el archivo que la respalda, o aparece como «falta». No hay puntaje.
5. Escribe una hoja para quien decide, en español o en inglés. Cada parte dice si lo midió la herramienta, si se deriva de eso o si lo declaró alguien.
6. También puede escribir esa hoja en texto simple y en PDF. La que vale es la de Markdown; si se altera una copia de la hoja, se nota. El PDF usa las letras latinas corrientes: cualquier otra aparece con su número, por ejemplo [U+03B1].

Antes de firmar se compara la huella de la revisión, que usted anotó fuera de la carpeta, y se corren otra vez las pruebas: así nadie puede prepararle una revisión falsa. Al cerrar se verifica todo de nuevo, incluido que el código siga siendo el que se revisó.

`consult.py` es opcional: hace una pregunta a un modelo por medio de [MODEC-CE](https://github.com/g-guarin/modec-ce) y guarda la respuesta entera. Usa MODEC-CE `v0.4.2` desde la carpeta clonada, no instalado como paquete.

## Qué no hace

- No comprueba que ese contexto sea cierto: un archivo muestra que se guardó.
- Recomienda; decide una persona, que puede apartarse de la recomendación.
- No demuestra que un programa sea correcto.
- No se ha medido con agentes reales ni con software de investigación real. El ejemplo es simulado.
- Valen los límites de sus tres partes, que van copiadas sin cambios en `src/research_change_review/_parts`.

Los comandos están en `README.md`.
