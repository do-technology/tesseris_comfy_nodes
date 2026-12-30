[English](README.md) · **Castellano**

# tesseris_comfy_nodes

Nodos personalizados de ComfyUI de OnCloud Studio. Con licencia GPL-3.0-or-later (véase `LICENSE`).

Se ejecutan dentro de la build del motor ComfyUI de OnCloud (`tesseris_rez_ext` `builds/comfyui`), que fija este repositorio
por commit y no carga ningún otro nodo personalizado.

| Nodo | Categoría | Qué hace |
|---|---|---|
| OnCloud · Plate | OnCloud/inputs | Marcador de entrada de una plancha: carga una secuencia EXR float; devuelve imágenes, números de fotograma del estudio y el primer fotograma |
| OnCloud · Matte | OnCloud/inputs | Marcador de entrada de un matte: carga el canal alfa (o el primero) como máscara |
| OnCloud · Object | OnCloud/inputs | Marcador de entrada de la descripción de un objeto (texto) |
| OnCloud · Number | OnCloud/inputs | Marcador de entrada de un número (float y entero redondeado) |
| OnCloud · Load version | OnCloud | Carga un pack de una versión de OnCloud; la carpeta la resuelve el ejecutor o el Importer |
| OnCloud · Render | OnCloud | La única salida de un preset (la persona elige Contents, Precision, Each Run y Colour space; OnCloud rellena la carpeta, el nombre y los números de fotograma): escribe una secuencia EXR con los números de fotograma del estudio, la disposición de canales declarada (`rgb`, `rgba`, `z`, `a`), píxeles half o float y atributos de procedencia `oncloud:*`. Con la disposición `a`, las `layers` opcionales se escriben como canales extra `<name>.A` después de `A`, en el orden de las claves |
| OnCloud · Track Objects | OnCloud/matte | Convierte los datos de seguimiento de SAM3 en un matte suave al tamaño de la plancha: la unión de todos los objetos vistos (`mask`) y una capa por objeto seguido (`obj1`, `obj2`, ..., como máximo `max_objects`; los objetos que nunca se ven se dejan fuera; el tope se aplica solo a las capas) |
| OnCloud · Guided Matte Edge | OnCloud/matte | Filtro guiado que ajusta un matte (y cada capa) a la luminancia Rec.709 de la imagen guía. La guía debe estar codificada para pantalla (0..1), como la plancha de pantalla con la exposición subida que da el ejecutor; su luminancia se limita a 0..1. `mask` es opcional cuando `layers` está conectado: la máscara de salida es entonces el máximo de las capas filtradas, y una máscara conectada debe ser igual al máximo de las capas sin filtrar (dentro de 1e-6); radio `max(2, round(radius_at_4k * width / 3840))`, regularización `eps`, resultados limitados a 0..1 |
| OnCloud · Load LoRA | OnCloud/models | Aplica un LoRA aprobado de OnCloud del proyecto (elegido en el nodo entre los LoRA visibles en el proyecto) al modelo de difusión con una intensidad, tras comprobar el sha256 del fichero; devuelve el modelo y el disparador del LoRA |
| OnCloud · Load EXR sequence | OnCloud/exr | Cargador de secuencias EXR float (el `LoadImage` del núcleo lee 8 bits con Pillow) |
| OnCloud · Save EXR sequence | OnCloud/exr | Escritor de secuencias EXR float o half |

Cada marcador lleva un `name` que coincide con una ranura de entrada declarada por el preset. El ejecutor (`tesseris_comfy`) rellena
las carpetas, los rangos de fotogramas y los atributos antes de enviar el grafo. Los fotogramas se numeran como enteros con cualquier relleno,
se conservan los huecos y los ficheros se escriben de forma atómica (un fichero parcial oculto que se renombra en su sitio). Cuando
`TESSERIS_COMFY_JOB_ROOT` está definida (el ejecutor la fija a la carpeta privada del trabajo), cada nodo se niega a leer o escribir
fuera de ella, así que una petición al servidor de loopback no puede llegar a las planchas ni a las versiones publicadas.

La página de la workstation (`web/oncloud.js`) añade el menú y el panel de OnCloud y trata el workfile de OnCloud abierto como
lo hace Nuke: la pestaña y el título de la ventana muestran su nombre, el punto de «sin guardar» y `*` aparecen solo tras cambios desde el último
guardado, Ctrl+S lo guarda en su sitio a través del host de OnCloud (`POST /oncloud/workfile/save`), y Guardar como abre OnCloud Save
File. Guardar, Guardar como, Renombrar y Borrar en una pestaña de workfile de OnCloud nunca escriben en el almacenamiento de workflows propio de ComfyUI;
los demás guardados de ComfyUI (blueprints de subgrafos, el Guardar como del constructor de apps) no cambian.

Las capas de matte viajan entre nodos como `ONCLOUD_LAYERS`: un diccionario de nombre de capa a una `MASK` `[frames, height, width]`.

Requisitos dentro del motor: `numpy`, `torch`, `OpenImageIO` (enlaces de Python). Las pruebas unitarias se ejecutan con
`PYTHONPATH=python python -m unittest discover -s tests`; con solo la biblioteca estándar se saltan las pruebas de matte y de capas,
así que hay que ejecutarlas con el Python del motor, que tiene `torch`, `numpy` y `OpenImageIO`. La CI ejecuta todas las pruebas en un
runner alojado por GitHub con Python 3.12 y las versiones del motor de los tres (torch para CPU), instalados con
`--require-hashes` desde `requirements-ci.txt`. Para cambiar una versión, se edita `requirements-ci.in` y se regenera:

```
uv pip compile requirements-ci.in --python-version 3.12 --python-platform x86_64-manylinux_2_28 --generate-hashes \
  --index-url https://pypi.org/simple --extra-index-url https://download.pytorch.org/whl/cpu \
  --index-strategy unsafe-best-match --emit-index-url --no-header --no-annotate -o requirements-ci.txt
```
