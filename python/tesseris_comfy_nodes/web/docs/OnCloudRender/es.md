# OnCloud · Render

Escribe los fotogramas EXR de cada Run en el pack de la tarea y registra la versión. OnCloud rellena por ti la carpeta,
el nombre de los archivos y los números de fotograma.

1. Conecta las imágenes. Para un mate, conecta también la máscara; conecta los fotogramas para conservar la numeración
   del plate.
2. Elige qué escribir: **Contenido** (Color, Color + alfa, Profundidad o Solo alfa), **Precisión** (Half o Float; la
   profundidad siempre es Float) y **Espacio de color** (ACEScg salvo que la tarea pida otro).
3. Elige **Cada Run**: un pack nuevo cada vez, o sobrescribir el pack más reciente. La línea al pie del nodo muestra
   dónde cae el próximo Run: el pack, si es nuevo o sobrescribe, y la versión.
4. Pulsa **Run**. OnCloud escribe los EXR en el pack de la tarea y registra la versión.

En **Más** puedes dar una descripción a la versión o elegir otra versión.
