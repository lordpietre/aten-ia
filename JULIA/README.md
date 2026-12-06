# JULIA

JULIA es un asistente de voz local para Ubuntu y GNOME, con un indicador en la barra superior. Usa aten-ia, llama.cpp con TurboQuant y memoria Memvid. El chat se puede ocultar y volver a abrir desde el indicador; no es una ventana que haya que dejar siempre visible.

El diseño de las próximas funciones (hora, apertura de archivos, descargas, paquetes, conversaciones, aprendizaje y sandbox) está en [SDD_MEJORAS.md](SDD_MEJORAS.md).

## Instalar y arrancar

Instala el paquete proporcionado con el instalador de aplicaciones o con:

```bash
sudo apt install ./julia-voz_0.1.0_amd64.deb
```

Abre **JULIA** en el menú de aplicaciones: aparecerá un panel con botones para hablar, escribir o abrir un proyecto. Puedes cerrarlo y volver a abrir JULIA desde el menú de aplicaciones, o usar el indicador JULIA de la barra superior. En Ubuntu es necesaria la extensión **Ubuntu AppIndicators** activa para el indicador; el paquete instala su dependencia, pero si el usuario la ha desactivado tendrá que activarla desde Extensiones. El `.deb` incluye el programa, el reconocedor Vosk y su modelo de voz en español. No requiere instalar Rust ni pip. El paquete disponible es para **amd64** y está construido en Ubuntu 24.04; la compatibilidad con Ubuntu 26.04 debe verificarse allí.

En el primer inicio descarga Qwen2.5 1.5B Instruct Q4_K_M (~1,1 GB) desde Hugging Face y verifica su SHA-256. Mientras descarga y carga, se puede escribir o hablar: JULIA indicará que está cargando y enviará una solicitud pendiente al finalizar. La barra de estado muestra el progreso de la descarga y permite cancelarla; si el motor falla o se cancela, **Reintentar motor** lo inicia otra vez sin borrar el historial. Mientras el modelo carga, las consultas directas al equipo (temperatura, memoria, disco, CPU, red y archivos del proyecto) siguen disponibles. La primera descarga necesita Internet y espacio libre. Las solicitudes se procesan de una en una.

Las consultas al equipo son deterministas y no dependen de que el modelo «decida» usar una herramienta: se reconocen aunque haya errores de escritura como «temperratura». Escribe «ayuda» o pulsa **?** para ver el catálogo: temperatura, memoria, disco, CPU, red, sistema, lectura de archivos y pruebas de proyecto. La herramienta de red muestra solo direcciones locales; no consulta servicios externos.

La ventana sigue el tema claro u oscuro de GNOME, permite seleccionar y copiar el texto y muestra los bloques de código con tipografía monoespaciada. El borrador escrito se conserva mientras el motor trabaja.

Pulsa **Hablar**, habla y después **Terminar de hablar** en el panel de grabación. El audio se procesa en el equipo y la respuesta se pronuncia mediante Speech Dispatcher. Elige el micrófono deseado en la configuración de sonido de Ubuntu. Se puede escribir en lugar de hablar y consultar la última respuesta. El micrófono solo se activa al pulsar Hablar.

## Proyectos y aprendizaje

Selecciona **Mirar un proyecto** y elige su carpeta; también puedes decir o escribir «mira este proyecto» para que JULIA solicite la carpeta. Analiza hasta 200 archivos de código y texto, con un máximo de 512 KiB por archivo y 8 MiB en total. Omite carpetas ocultas, `target`, `node_modules`, `vendor`, `dist`, `build`, `venv`, `__pycache__` y enlaces simbólicos. Solo accede a la carpeta seleccionada; no ejecuta su código. Después puedes preguntar por el proyecto. La búsqueda se basa en palabras clave, por lo que puede no recuperar todos los fragmentos pertinentes.

También puedes pedir «lee el archivo ruta/dentro/del/proyecto». JULIA muestra el contenido con números de línea, limitado a 256 KiB y 400 líneas. Solo lee rutas dentro de la carpeta elegida: rechaza rutas absolutas, `..`, enlaces que salgan del proyecto, archivos binarios y nombres habituales de credenciales (`.env`, claves privadas y almacenes de certificados).

Para ejecutar las pruebas del proyecto, pide «ejecuta las pruebas del proyecto». JULIA muestra la carpeta y un comando fijo (Cargo, `unittest` o `npm`) y exige confirmación antes de iniciarlo. La ejecución usa tus permisos, tiene un límite de 60 segundos y de salida, y se puede cancelar. Indexar un proyecto no ejecuta su código; la única ejecución de procesos es esta prueba confirmada.

Al detectar un lenguaje en un mensaje, archivo o proyecto, intenta primero el equivalente a `/learn`: descarga hasta tres recursos de ese lenguaje del catálogo de aten-ia, los indexa y los guarda en `.mv2`; después responde. Por ejemplo, «hazme algo en C» activa el aprendizaje de C, y un archivo `.py` activa el de Python. La detección es heurística: admite Python, Rust, JavaScript, TypeScript, C, C++, Java, Go, PHP y C#. Los archivos de proyecto que mencionan lenguajes adicionales pueden activarlos también. Si el catálogo o sus recursos fallan, muestra una notificación, responde con lo disponible y vuelve a intentar el aprendizaje en una consulta posterior. Las descargas de documentación necesitan Internet y cada recurso tiene un plazo de 20 segundos y un límite de 5 MiB. No se envían a estos sitios las conversaciones ni el audio.

## Agente y herramienta (tool calling)

JULIA usa dos rutas para no gastar tokens en lo sencillo:

- **Ruta determinista**: temperatura, memoria, disco, CPU, red, sistema y lecturas explícitas de archivos se ejecutan directamente, sin pedir al modelo que decida. Varias consultas al equipo en un mismo mensaje («temperatura y memoria») se resuelven también sin el modelo. Tolera errores de escritura.
- **Ruta de agente (🛠)**: para tareas de varios pasos, activa el botón 🛠 o escribe una petición como «lista los archivos y resúmeme los cambios». El modelo recibe un catálogo compacto de herramientas y responde solo con JSON; Python valida la acción, pide confirmación si hace falta, la ejecuta y devuelve el resultado al modelo. El bucle se limita a 4 pasos.

Herramientas del agente:

| Herramienta | Función |
|---|---|
| `fs.list`, `fs.glob`, `fs.grep` | Listar, buscar por patrón y buscar texto dentro del proyecto |
| `fs.read`, `fs.write`, `fs.edit`, `fs.delete` | Leer, crear/sobrescribir, reemplazar y borrar archivos |
| `fs.open` | Abrir un archivo con la aplicación predeterminada |
| `host.datetime` | Fecha, hora y zona horaria local |
| `web.download` | Descargar una URL a `~/Downloads` |
| `shell.run` | Ejecutar un comando dentro del proyecto, sin shell libre ni tuberías |
| `web.fetch`, `web.search` | Descargar una URL o buscar en la web |
| `todo.read`, `todo.write` | Leer y guardar una lista de tareas |
| `task` | Delega una subtarea acotada (2 pasos, sin recursión) |
| `project.select`, `project.tests` | Elegir proyecto y ejecutar sus pruebas |
| `host.*` | Temperatura, memoria, disco, CPU, red y sistema |

Las escrituras, borrados, comandos y accesos web muestran la acción y piden confirmación. Las lecturas y búsquedas no modifican nada. Las rutas quedan confinadas al proyecto seleccionado; las credenciales habituales no se muestran al leer.

Límites actuales: `task` delega en el mismo agente, sin sesión independiente ni recursión; `shell.run` no admite `|`, `>`, `;` ni `&&`; la búsqueda web depende de DuckDuckGo y puede ser bloqueada; y un modelo de 1,5B puede equivocarse al elegir herramientas, por lo que la ruta determinista sigue siendo la preferida para consultas claras.

## Código, sandbox y métricas

Las peticiones de programación («haz una función en Python…», «corrige este código…») usan un prompt específico de programación: JULIA escribe código completo con sus imports y no responde que no puede acceder al hardware. Puedes pedir que se pruebe en el sandbox:

- `sandbox.run` ejecuta Python con **bubblewrap**: sin red, `$HOME` oculto, sistema de solo lectura y un directorio temporal de trabajo.
- Las peticiones explícitas «ejecuta en el sandbox este código: …» extraen el código y lo ejecutan directamente tras confirmación, sin depender del planificador.
- Límites: 64 KiB de código, 32 KiB de salida, 10 s por defecto (máximo 15 s), CPU/memoria/ficheros acotados.
- Requiere `bubblewrap`. El paquete incluye un perfil de AppArmor para `bwrap` y lo carga al instalar, porque Ubuntu 24.04 restringe los namespaces de usuario. La ejecución se confirma antes de iniciarse.

La barra de estado muestra `Contexto: N · X tok/s · tokens` después de cada respuesta o planificación. El tamaño de contexto procede del backend y la velocidad se calcula con los tokens reales generados y el tiempo medido.

## Historial de entrada y copia

- **↑** recupera el último mensaje que escribiste; **↑** otra vez el anterior; **↓** avanza y al final devuelve el borrador que estabas escribiendo.
- El botón **⧉** o **Copiar conversación** en el indicador copia el título y todos los mensajes, no solo el último.
- El menú **☰** permite cambiar de conversación o crear otra.

## Conversaciones

Cada conversación se guarda en su propio archivo atómico:

```text
~/.local/share/julia/conversations/<id>.json
```

El botón **☰** abre la lista de conversaciones (título, fecha y número de mensajes) y permite crear una nueva. Al arrancar se recupera la más reciente. El modelo genera un título breve tras el primer intercambio; mientras responde se usa un título provisional y, si falla, se conserva el provisional. El historial antiguo de `chat/history.json` y los segmentos `.mv2` se migran sin borrar datos.

## Procesamiento en CPU o GPU

El botón **⚙** abre la configuración de procesamiento. JULIA detecta NVIDIA con `nvidia-smi` y permite elegir:

- **CPU**: usa el backend AVX2 o genérico según las instrucciones del procesador.
- **GPU NVIDIA (CUDA)**: usa `julia-backend-cuda` con todas las capas en la GPU (`JULIA_N_GPU_LAYERS=999`).

Al guardar, el motor se reinicia con el backend elegido y el historial se conserva. El modo se guarda en `~/.local/share/julia/backend`. Si no hay GPU NVIDIA o falta el backend CUDA, la opción GPU aparece desactivada y se sigue usando CPU.

El `.deb` incluye el backend CUDA y declara las dependencias de ejecución (`libcudart12`, `libcublas12`, `libcuda1`). Para compilarlo en otro equipo hacen falta el toolkit CUDA y `g++-12`:

```bash
sudo apt install nvidia-cuda-toolkit g++-12
./JULIA/compilar-gpu.sh
```

Por defecto compila para `sm_50` (Quadro K2200/Maxwell). Para otra GPU, ajusta `JULIA_CUDA_ARCH` (por ejemplo `61`, `75` u `86`). La GPU debe tener suficiente VRAM para el modelo y el contexto; con 4 GiB y Qwen2.5 1.5B Q4 funciona.

Medición en este equipo (Quadro K2200, 4 GiB, Qwen2.5 1.5B Q4_K_M, 64 tokens): CPU AVX2 ~82,6 s; GPU CUDA ~17,0 s. La carga del modelo fue ~2,1 s en CPU y ~1,2 s en GPU.

Datos y configuración: `~/.local/share/julia/` (`JULIA_HOME` permite cambiarlos). El campo `model` de `config.json` puede configurarse con otros modelos GGUF y su plantilla compatible. `ATEN_THREADS=4 julia-voz` limita los hilos de inferencia. Desinstalar el paquete no borra los datos personales.

El modelo de lenguaje y el de voz son pequeños y pueden cometer errores, especialmente con nombres técnicos. JULIA no incluye el lector EPUB opcional; PDF y los archivos de texto compatibles siguen disponibles. No ejecuta comandos libres ni instala compiladores; la única ejecución de procesos es la prueba de proyecto confirmada. Incorporar documentación a Memvid no modifica los pesos del modelo. El paquete solo utiliza CPU y selecciona automáticamente el motor AVX2 si el procesador lo admite; en otros equipos usa un motor genérico, que puede ser considerablemente más lento.

## Compilar y empaquetar

Hace falta el repositorio completo y las dependencias de compilación de aten-ia, Rust fijado por `memvid-agent-core/rust-toolchain.toml`, `dpkg-dev`, `binutils` y herramientas básicas de Debian. Para compilar las variantes genérica y AVX2 del motor:

```bash
./JULIA/compilar-portable.sh
```

El empaquetador necesita libvosk 0.3.45 para amd64 y el modelo español 0.42 ya descargados. Durante el desarrollo se pueden preparar con `./JULIA/preparar-voz.sh`. Se pueden indicar otras rutas de los mismos artefactos con `JULIA_VOSK_LIB` y `JULIA_VOSK_MODEL`. Ejecuta:

```bash
./JULIA/crear-deb.sh
```

Genera `JULIA/dist/julia-voz_0.1.0_amd64.deb` y su SHA-256. `JULIA_BACKEND_GENERIC`, `JULIA_BACKEND_AVX2` y `JULIA_DEB_OUTPUT` permiten cambiar los binarios y el destino del paquete. El modelo de voz se distribuye bajo Apache 2.0; la documentación y atribuciones se incluyen en el paquete. El modelo de lenguaje se descarga por separado durante el primer inicio.

## Verificación

Las pruebas comprueban la cola durante la carga, la activación del selector de proyecto, la detección de C/Python, la exclusión de archivos no deseados, la lectura confinada de archivos del proyecto, la tolerancia a errores de escritura y la herramienta de red con un `/proc` y `/sys` simulados. El bucle de agente se prueba con planes simulados: herramienta y respuesta final, JSON inválido con reparación, herramienta desconocida, confirmación denegada, cancelación y selección de proyecto. También se prueban las operaciones de archivo, el ejecutor de comandos, las tareas y la descarga web con un servidor local. Se cubren además el tema oscuro, los bloques de código, el progreso/cancelación de la descarga y el reinicio del motor. Una prueba de integración con un servidor local comprueba descarga de documentación, indexación y persistencia `.mv2`. La prueba de escritorio con AT-SPI abre el chat, ejecuta una herramienta, envía un mensaje y recupera el historial tras reiniciar. También se ha probado Vosk con audio sintético en español. La experiencia real depende del micrófono, de Speech Dispatcher y de que GNOME muestre los indicadores; es necesario probar esos elementos en el equipo de destino.
