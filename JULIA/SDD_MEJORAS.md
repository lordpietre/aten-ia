# SDD — Mejoras de funciones de JULIA

Versión: 0.1 · 6 de diciembre de 2026 · Estado: propuesta de trabajo.

## 1. Objetivo

Ampliar JULIA desde el MVP actual (chat, voz, herramientas locales, sandbox, CPU/GPU y conversaciones) hacia un asistente de escritorio completo, manteniendo tres principios:

1. **Lo simple no pasa por el modelo**: hora, temperatura, memoria, disco, archivos, conversaciones y descargas directas se resuelven con rutas deterministas.
2. **El modelo decide solo cuando aporta valor**: planificación de tareas, redacción, código y títulos.
3. **Toda acción sensible se confirma y se puede cancelar**: escribir, borrar, ejecutar, descargar, abrir, instalar o acceder a la red.

## 2. Estado de partida

- Chat GTK con historial persistente, conversaciones por archivo y títulos generados por el modelo.
- Herramientas de host: temperatura, memoria, disco, CPU, red, sistema y hora.
- Herramientas de proyecto: leer, listar, glob, grep, escribir, editar, borrar, abrir y ejecutar pruebas.
- Agente con planificador JSON, `shell.run`, `web.fetch`, `web.search`, `web.download`, `todo`, `task` y sandbox bubblewrap.
- Backends CPU generic/AVX2 y CUDA; selector en Configuración.
- Métricas de contexto y tokens por segundo.
- Paquete `.deb` con perfil AppArmor para `bwrap`.

## 3. Interfaz y conversaciones

### 3.1 Historial de entrada

- `↑` recupera el último mensaje enviado; `↑` de nuevo el anterior; `↓` avanza y al final restaura el borrador.
- No debe interferir con la edición multilínea: `↑` solo recupera historial si el cursor está en la primera línea o el campo está vacío.
- El historial es por conversación y no mezcla conversaciones.

**Aceptación:** enviar tres mensajes, pulsar `↑` tres veces y comprobar el orden; escribir un borrador, recuperar historial y volver con `↓` sin perder el borrador.

### 3.2 Copiar y exportar

- Botón **⧉** y entrada de menú **Copiar conversación**.
- Copia el título, la fecha, el rol, la marca temporal y **todos** los mensajes, no solo el último.
- Exportar a Markdown/JSON en `~/Downloads` o en el proyecto, con confirmación.
- Copiar un mensaje individual sigue disponible mediante selección.

**Aceptación:** copiar una conversación de usuario + herramienta + respuesta y verificar que el portapapeles contiene los tres mensajes y el título.

### 3.3 Lista de conversaciones

- Botón **☰** con título, fecha y número de mensajes.
- Crear, abrir, renombrar y borrar conversaciones con confirmación.
- Búsqueda por título y fecha.
- La conversación activa se recupera al reiniciar; si el archivo está corrupto, se conserva y se avisa.

### 3.4 Accesibilidad y presentación

- Navegación completa por teclado, foco visible y etiquetas accesibles.
- Tema claro/oscuro, contraste, escalado y tipografía del sistema.
- Bloques de código seleccionables con botón de copia.
- Indicador de estado del motor, descarga y herramientas.

## 4. Aprendizaje de lenguajes y documentación

### 4.1 Comportamiento esperado

Cuando el usuario dice **«aprende X»**, **«aprende de X»** o **«/learn X»**:

1. Se identifica X aunque no esté en la lista corta (Lisp, Scheme, Racket, Clojure, Haskell, Ruby, Kotlin, Swift, Scala, Lua, Perl, Elixir, Dart, Bash, SQL, Fortran, etc.).
2. Se descargan hasta tres recursos del catálogo, prefiriendo HTML/texto sobre PDF/EPUB.
3. Se extraen, fragmentan y guardan en Memvid `.mv2`; se actualiza el índice.
4. Se responde con un resumen determinista («He incorporado N fragmentos…»).
5. La siguiente pregunta usa RAG sobre esos fragmentos.

### 4.2 Reglas

- **Aprendizaje explícito fuerza la descarga**, aunque el lenguaje figure en `installed` (permite reparar un índice vacío o incompleto).
- El aprendizaje automático por mención de lenguaje solo actúa si no está instalado.
- Los PDFs se usan solo si no hay suficientes recursos de texto, y su extracción está protegida contra pánicos.
- Límites: 3 recursos, 5 MiB por recurso, 20 s por petición, timeout total visible.
- Estado visible: buscando catálogo, descargando, extrayendo, indexando, completado o error.
- Si el catálogo no está disponible: aviso, reintento posterior y no marcar como aprendido.

### 4.3 Cobertura de lenguajes

Añadir detección y pruebas para:

- Lisp, Scheme, Racket, Common Lisp, Clojure.
- Haskell, Ruby, Kotlin, Swift, Scala, Lua, Perl, Elixir, Dart.
- Bash/Shell, SQL, Fortran.
- Los ya existentes: Python, Rust, JavaScript, TypeScript, C, C++, Java, Go, PHP, C#.

**Aceptación:** `aprende lisp` descarga e integra al menos un fragmento; `aprende python` funciona incluso si `installed` ya contiene Python; una pregunta posterior recupera fragmentos de Memvid.

## 5. Herramientas del sistema

### 5.1 Hora y fecha

- `host.datetime`: fecha, hora, zona horaria y fuente (reloj del sistema).
- Ruta determinista para «¿qué hora es?», «¿qué fecha es hoy?», «dime la hora».
- No consulta el modelo ni descarga nada.

### 5.2 Abrir archivos y aplicaciones

- `fs.open`: abre un archivo del proyecto con `xdg-open` tras confirmación.
- Se distingue de `fs.read`: leer muestra contenido; abrir lanza la aplicación predeterminada.
- Rutas confinadas al proyecto; no se abre como root.
- `app.open`: abrir una aplicación del escritorio por nombre permitido, con confirmación y sin argumentos arbitrarios.
- `url.open`: abrir una URL http/https en el navegador, con confirmación.

### 5.3 Descargas

- `web.download`: descarga una URL a `~/Downloads`, con nombre saneado, límite de 64 MiB, sin ejecutarla, sin sobrescribir y con confirmación.
- Mostrar URL, nombre, tamaño y destino antes de descargar.
- Prohibir `file://` y esquemas desconocidos.
- Las descargas no se ejecutan automáticamente.

### 5.4 Paquetes y programas

- `package.install` (fase posterior): instalar un paquete con `pkexec`/APT, mostrando nombre, repositorio y consecuencias; nunca guardar contraseñas.
- `package.search` / `package.info`: consultas de solo lectura.
- `package.remove`: confirmación reforzada y lista de dependencias afectadas.
- Los paquetes descargados por `web.download` no se ejecutan automáticamente.

### 5.5 Otras herramientas previstas

| Herramienta | Descripción | Confirmación |
|---|---|---|
| `host.battery` | Estado y porcentaje de batería | No |
| `host.processes` | Procesos con más CPU/RAM | No |
| `host.services` | Estado de servicios systemd de usuario | No |
| `host.screen` | Resolución, escalado y monitores | No |
| `host.audio` | Dispositivos y volumen (PulseAudio) | No |
| `host.sensors` | Temperaturas, ventiladores y voltajes | No |
| `host.uptime` | Tiempo encendido y carga | No |
| `net.speed` | Prueba de latencia/velocidad acotada | Sí |
| `clipboard.copy` | Copiar texto al portapapeles | No |
| `clipboard.read` | Leer texto del portapapeles con aviso | Sí |
| `notify.send` | Notificación de escritorio | No |
| `media.control` | Reproducir/pausar/siguiente | Sí |
| `file.attach` | Adjuntar un archivo al chat | Sí |
| `pdf.read` | Extraer texto de un PDF del proyecto | No |
| `image.read` | Metadatos de imagen; sin visión si el modelo no la soporta | No |
| `url.open` | Abrir URL en el navegador | Sí |
| `app.open` | Abrir aplicación del escritorio | Sí |
| `package.*` | Buscar/instalar/eliminar paquetes | Sí |

## 6. Agente y sandbox

- El planificador recibe solo herramientas relevantes y un contexto reciente acotado.
- Las acciones de lectura devuelven el resultado directamente; las de escritura/ejecución muestran confirmación.
- `sandbox.run`: Python con bubblewrap, sin red, `$HOME` oculto, sistema de solo lectura, límites de CPU/RAM/ficheros, 10 s por defecto y 64 KiB de código.
- Añadir lenguajes al sandbox (Node, Bash) con imágenes/herramientas preinstaladas y límites equivalentes.
- Añadir transferencia de archivos de entrada/salida del sandbox de forma explícita.
- Prohibido ejecutar código sin sandbox o sin confirmación.
- `task` delega en el mismo agente, sin recursión y con dos pasos.

### 6.1 Permisos

- Lecturas: permitidas tras seleccionar proyecto o tras una petición explícita.
- Escrituras/borrados/ejecuciones/descargas/instalaciones: confirmación con acción, ruta/URL, comando y consecuencias.
- Credenciales: no leer `.env`, claves privadas ni almacenes de certificados desde el chat.
- Operaciones fuera del proyecto o privilegiadas: deshabilitadas hasta disponer de autorización específica.

## 7. Motor, CPU/GPU y rendimiento

- Selector CPU/GPU con detección NVIDIA, VRAM y driver.
- Backend CUDA compilado por arquitectura (`JULIA_CUDA_ARCH`); fallback CPU si no hay GPU o CUDA.
- Mostrar contexto, tok/s, tokens de prompt y de respuesta.
- Medir latencia de arranque, primer token y RAM; no prometer velocidad sin medición.
- Futuro: tool calling nativo con gramática JSON, caché de prefijo KV y modelos mayores si el hardware lo permite.

## 8. Persistencia

- Una conversación por archivo en `~/.local/share/julia/conversations/<id>.json`.
- Título, fechas, mensajes, IDs, roles y metadatos de herramientas.
- Escritura atómica, `0600`, directorio `0700`.
- Migración idempotente de `chat/history.json` y `.mv2`; nunca borrar datos.
- Copia de seguridad y restauración; exportación Markdown/JSON.
- Recuperación tras cierre inesperado y detección de archivos corruptos sin sobrescribir.

## 9. Seguridad y privacidad

- Confirmaciones explícitas y cancelación en todas las operaciones sensibles.
- Sin `sh -c` con texto del modelo; argumentos separados.
- Sin ejecución automática de descargas.
- Sandbox sin red y sin `$HOME`.
- Límites de salida, tiempo y tamaño.
- No guardar contraseñas ni secretos en logs.
- Registro de operaciones sin conversaciones completas innecesarias.

## 10. Pruebas y aceptación

- Unitarias: enrutado, hora, apertura, descargas, conversaciones, títulos, historial de entrada, copia, aprendizaje.
- Integración: catálogo local, descarga de recursos, `.mv2`, RAG, sandbox, CPU/GPU.
- UI: teclado, `↑`/`↓`, copiar conversación, lista ☰, temas claro/oscuro.
- Seguridad: rutas fuera del proyecto, credenciales, confirmaciones denegadas, timeouts, cancelación.
- Paquete: instalación limpia, upgrade, desinstalación sin borrar datos, Ubuntu 24.04 y 26.04.

## 11. Roadmap

### P0 — inmediato

- Historial de entrada `↑`/`↓` y copia completa de conversación.
- Títulos de conversación y lista ☰ estables.
- Aprendizaje explícito de Lisp y del resto de lenguajes; Python forzado y verificado.
- `host.datetime`, `fs.open` y `web.download`.
- SDD y documentación actualizada.

### P1 — siguiente

- Exportar/importar conversaciones, renombrar y borrar.
- `url.open`, `app.open`, portapapeles, notificaciones.
- `package.search`/`package.info` y descargas desde el agente con progreso.
- Sandbox Node/Bash y transferencia de archivos.

### P2 — posterior

- `package.install`/`remove` con `pkexec` y confirmación reforzada.
- Tool calling nativo con gramática/JSON schema.
- Búsqueda híbrida, caché KV, streaming y modelos mayores.
- Integración con OpenCode y otros clientes.

## 12. Decisiones abiertas

- ¿El título debe generarse con el modelo principal o con un modelo pequeño dedicado?
- ¿Se permite abrir archivos fuera del proyecto? Propuesta: no sin autorización explícita.
- ¿Las descargas van siempre a `~/Downloads` o también al proyecto?
- ¿El sandbox debe aceptar otros lenguajes además de Python en P0?
- ¿Se ofrece instalación de paquetes desde la interfaz o se delega al usuario?
