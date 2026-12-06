# Plan de implementación — JULIA

Estado: implementación P0 parcial. Verificado en Ubuntu 24.04.5 LTS/GNOME Shell 46; quedan pendientes la comprobación en GNOME 50/Ubuntu 26.04, la unificación completa del historial en `.mv2` y las mediciones reales. El `.deb` se ha regenerado con este código. **Prioridad inmediata: un MVP funcional que ejecute herramientas del sistema, con chat persistente y visibilidad de lo que hace.** La consulta de temperatura es una prueba representativa, no el alcance completo. Los módulos adicionales se irán añadiendo después, fuera de la entrega de hoy.

Referencia: `SDD.md`. El repositorio remoto se mantiene temporalmente solo con `README.md` por instrucción del propietario; el prototipo local basado en aten-ia y sus datos se conservan.

## Paso 1 — Diagnosticar y desbloquear el flujo actual

- [ ] Reproducir la solicitud que inicia la descarga del modelo de herramientas y queda esperando; registrar versión, secuencia y errores sin guardar datos privados. No atribuir una causa antes de reproducirla. **Pendiente: no reproducido en esta revisión.**
- [x] Evitar la descarga automática de otro modelo para una solicitud que pueda resolver una herramienta ya disponible. Mostrar carga, descarga, progreso, plazo, cancelación y errores; no dejar el chat inmóvil.
- [x] Mantener el modelo ya instalado como opción funcional; evaluar un modelo con tool calling solo si el flujo lo necesita y tras comprobar compatibilidad y recursos.

**Aceptación:** la petición siempre termina en resultado, error o cancelación visible; el usuario puede seguir utilizando la aplicación sin una descarga inesperada.

## Paso 2 — Ejecutar herramientas reales del sistema

- [x] Crear un registro mínimo de herramientas con disponibilidad, argumentos y resultados validados; conectar selección → ejecución → resultado → respuesta en el chat. No limitarse a mostrar texto generado por el modelo. Se añadió además tool calling con un planificador JSON acotado a 4 pasos y herramientas de archivos, comandos, web, tareas y proyecto.
- [x] Incorporar al menos diagnóstico de CPU/memoria/disco y sensores, lectura de archivos de un proyecto seleccionado, y ejecución de una prueba o comando concreto dentro del proyecto tras confirmación explícita. No ejecutar como root ni pasar texto del modelo a un shell libre.
- [x] Capturar salida y código de retorno, mostrar herramienta y destino, imponer límites de tiempo y tamaño, permitir cancelación y comunicar errores. Las operaciones que modifican archivos o ejecutan procesos exigen confirmar la acción.
- [x] Para temperatura, leer sensores reales del equipo, identificar fuente/componente y unidades, e informar cuando no hay datos. No descargar otro modelo para una lectura directa.

**Pruebas necesarias:** selección y argumentos, rutas permitidas/prohibidas, salidas, errores, ausencia de permisos o sensores, proceso simulado, timeout, cancelación y confirmación; fixtures para sensores de temperatura y una prueba real de extremo a extremo. Temperatura es una de las pruebas, no la única herramienta.

## Paso 3 — Chat persistente y accesible desde el icono

- [x] Al pulsar el icono, desplegar/ocultar el chat. **Implementado con el evento `opened` de AppIndicator; falta comprobar el comportamiento exacto en GNOME 50/Wayland.**
- [x] Mostrar mensajes, resultados de herramientas, progreso, errores y voz en un mismo hilo; permitir escribir durante la carga y conservar el borrador.
- [ ] Persistir conversaciones en `.mv2` con IDs, orden y recuperación tras reiniciar; conservar el historial previo mediante migración probada sobre copias. Recuperar contexto acotado para el modelo. **Parcial: el historial visual usa JSON atómico y las conversaciones de inferencia se escriben en `.mv2`; falta unificar IDs/orden y los mensajes de herramienta en `.mv2`.**
- [x] Aplicar un diseño Ubuntu/GNOME con GTK/libadwaita, modo claro/oscuro, teclado, contraste, copia y bloques de código. **Falta la comprobación con lector de pantalla en GNOME 50.**

**Pruebas necesarias:** clic del icono, abrir/cerrar, reiniciar, interrupción durante escritura, duplicados, historial largo, lector de pantalla/teclado, voz y fallos del backend.

## Paso 4 — Entregar un MVP verificable

- [ ] Integrar pasos 1–3 y probar consultas reales del equipo y un comando de proyecto aprobado; reflejar en el chat cada ejecución y su resultado. **Las pruebas unitarias cubren el flujo; falta la prueba real de extremo a extremo con el modelo.**
- [ ] Medir tiempo de inicio, respuesta y RAM en hardware representativo; documentar limitaciones reales.
- [ ] Actualizar el `.deb` nativo, licencias y documentación; probar instalación, actualización, arranque y desinstalación sin borrar datos en Ubuntu 26.04 limpio. **`.deb` regenerado y verificado en Ubuntu 24.04; falta la instalación limpia en Ubuntu 26.04.**
- [x] Mantener recuperación frente a fallos, privacidad y permisos básicos; no añadir sistemas autónomos que no sean necesarios para el flujo.

**Aceptación del MVP:** el chat se abre desde el icono, recuerda la conversación y ejecuta herramientas útiles del host con resultados verificables; una solicitud de temperatura muestra la lectura o una ausencia explícita y nunca se queda esperando una descarga sin explicación.

## Después del MVP — Módulos y herramientas adicionales

No forman parte de la entrega de hoy. Se priorizarán una a una con pruebas de éxito, error, cancelación y permisos antes de habilitarlas:

| Herramienta futura | Ejemplos de verificación |
|---|---|
| Escritura y edición de archivos | Vista previa/diff, confirmación, directorio temporal, cancelación y rollback |
| Abrir aplicaciones o URL | Destino validado, permisos, aplicación inexistente y cancelación |
| Paquetes y cambios del sistema | Entorno desechable, confirmación específica, denegación y ausencia de privilegios; nunca guardar contraseñas |
| Más sensores y periféricos | Hardware presente/ausente, permisos, unidades y fuente del dato |
| Capacidades remotas o autónomas | Diseño y autorización específicos antes de implementarlas |

La prioridad no es completar la arquitectura histórica del README anterior. La prioridad es cerrar el flujo funcional y añadir módulos solo cuando estén justificados y probados.
