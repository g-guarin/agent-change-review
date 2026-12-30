# signed-lineage

Un registro encadenado, la decisión firmada de una persona sobre todo él, y un verificador aparte.

Autor: Giovany Guarín Ramírez. Apache-2.0. Versión 0.2.5, borrador. [In English](README.md)

## Qué hace

- Cada registro lleva la huella del anterior.
- Una persona firma «acepto» o «rechazo», con su motivo, sobre todo el registro. Su clave va protegida con contraseña: a un agente que trabaje en la misma cuenta no le basta el archivo.
- El verificador responde aceptado, rechazado, incompleto, alterado o «no se puede saber». Un paso exigido que nunca ocurrió da incompleto, nunca aceptado.

Necesita OpenSSL 3, que viene con Git para Windows y con casi todos los Linux.

En Windows avisa si el OpenSSL en uso es anterior a la referencia de su rama (3.5.10, 4.0.4 o 4.1.1, publicadas el 2026-12-01) o si su rama no está entre ellas: actualícelo antes de firmar. En Linux muestra la versión y no la compara, porque las distribuciones corrigen fallas sin cambiar el número. Es solo un aviso: no bloquea nada, no cambia ningún resultado y no usa internet.

## Qué no hace

- Permite notar una alteración; no la impide.
- Si alguien rehace toda la cadena, solo se nota por una firma o por una huella guardada en otro lugar.
- Si alguien quita del archivo un rechazo firmado, no se nota. Guarde una copia de las decisiones en otro lugar.
- La firma muestra qué clave decidió; no que lo anotado sea cierto, ni que la clave no se haya prestado o robado.
- Las horas las declara quien escribe: no hay sello de tiempo independiente.
- No ha tenido una revisión de seguridad externa.

Los comandos y el ejemplo están en `README.md`.
