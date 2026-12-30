# agent-step-record

Compara los pasos que anotó un agente de IA con reglas escritas por una persona y con los archivos que cambiaron de verdad.

Autor: Giovany Guarín Ramírez. Apache-2.0. Versión 0.2.2, borrador. [In English](README.md)

## Qué hace

- Lee el registro del agente (qué hizo, con qué herramienta, sobre qué archivo y para qué) y unas reglas que el agente no escribió.
- Responde «dentro de las reglas» (`IN_RULES`), «fuera» (`OUT_OF_RULES`) o «no se puede saber» (`CANNOT_TELL`), con los motivos.
- Compara dos fotos de la carpeta tomadas por quien revisa: así aparece un cambio que el agente no anotó.
- Solo las herramientas de la lista `writes` pueden cambiar archivos, y solo las que además están en `deletes` pueden borrarlos. Sin `deletes`, ninguna puede. Los archivos borrados siempre se enumeran.
- De la carpeta `.git` solo deja fuera lo que Git reescribe al trabajar (índice, objetos, ramas, registros y mensajes). La configuración, los `hooks` y sus ejemplos, y cualquier otro archivo puesto allí cuentan.
- El agente no se califica: un registro que diga «esto estaba permitido» no se lee.

## Qué no hace

- No detiene al agente: revisa después.
- No ve lo que el agente leyó o envió, ni un archivo cambiado y vuelto a dejar igual, ni carpetas vacías, permisos o datos ocultos que Windows permite pegar a un archivo.
- Una herramienta de la lista `writes` también puede crear archivos donde esté permitida.
- No ve algo escondido en `.git` con el nombre de un objeto, una rama, un registro o un mensaje.
- Vaciar un archivo, o quitarle pruebas por dentro, es editarlo, no borrarlo.
- Sin las dos fotos nunca responde `IN_RULES`.

Los comandos y los ejemplos están en `README.md`.
