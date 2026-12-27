# Super Smash Bros. Melee en la Xbox — el port UWP

Cómo coger el port de PC de *Super Smash Bros. Melee* (GameCube, 2001) —
[`999sian/melee-pc`](https://github.com/999sian/melee-pc), sobre la decompilación de
[doldecomp](https://github.com/doldecomp/melee)— y hacerlo correr **en una Xbox Series X o
Series S en modo desarrollador**, como un paquete UWP que compilas y firmas tú.

*(English: [README.md](README.md))*

No es una teoría: el juego arranca, lee el disco, crea la tarjeta de memoria, **se juega con mando**
y va a **59,86 FPS de media** (medidos en una partida de cuatro CPU de cuatro minutos).

## En qué consola se probó

**En una Xbox Series X y en una Xbox Series S**, las dos en modo desarrollador.

- **Series X** — donde se construyó y se midió. Toda cifra de aquí que no nombre una consola sale de
  esta.
- **Series S** — jugado con mando en diciembre de 2026, y **va bien**: es el mismo paquete, sin cambiar
  nada para esta consola. En una sesión de cuatro minutos y medio, el registro del propio juego da
  **59,8 FPS** de media, sin contar el arranque.

## Lo que hace raro a este port: dos compiladores

El código del juego describe los datos del disco con `scalar_storage_order("big-endian")`, una
extensión que **solo implementa GCC**. Una app UWP se compila con el ABI de MSVC, con clang o con el
compilador de Microsoft, y ninguno de los dos la tiene.

La salida es usar **dos compiladores a la vez**, y es lo que hace `tools/construir_uwp.py`: recorre el
`compile_commands.json` que escribe CMake para la versión de escritorio y manda cada orden a uno o a otro.

| Compilador | Qué compila | Objetos |
|---|---|---|
| **GCC** (MSYS2 UCRT64) | El C del juego, la matemática de Aurora y los `.c` del propio ejecutable | 1 048 |
| **clang** (llvm-mingw, `--target=x86_64-pc-windows-msvc`, `WINAPI_FAMILY_APP`) | El C++ (Aurora, RmlUi, abseil, imgui, fmt), freetype, sqlite3, xxhash, zstd y la capa UWP propia | 555 |

Después archiva una `.lib` por objetivo —226— y enlaza con `ld.lld` en modo `/appcontainer`, con
**base fija `0x10000000`, sin ASLR y sin entropía alta**, porque el juego guarda punteros del disco
en ranuras de 32 bits y todo lo que referencia tiene que vivir por debajo de 4 GB.

## Qué es este repositorio, y qué no

**Una receta y las herramientas que la aplican**, aplicadas a tu propia copia de `melee-pc`.

Aquí no hay **disco, ni datos del juego, ni ejecutable, ni `.msix`, ni mosaicos, ni sombreadores compilados,
ni las bibliotecas de UWP** (Dawn, SDL3, `libuwp`), que son binarios de otros.

Y hay un reparto que conviene entender, porque es lo que decide qué se puede publicar:

| | |
|---|---|
| **Aurora** (MIT, © 2022 Luke Street) | Sus **ocho** archivos van como parche aplicable: `patches/aurora-uwp.patch` |
| **`melee-pc`** (sin licencia) | **No se cambia ninguno de sus archivos, y ninguno está aquí.** Lo que le falta a una app empaquetada se pone desde fuera: [`docs/HOW-IT-WORKS.es.md`](docs/HOW-IT-WORKS.es.md) |
| **La capa UWP y las herramientas** (nuestras) | Todo: la entrada WinRT, el relleno del CRT de MinGW, dos cabeceras, el traductor de la compilación, el empaquetador, el que mete los sombreadores en el paquete y el partidor del disco |

## Qué hace falta antes

| | |
|---|---|
| Tu propio volcado | De tu copia de *Melee* de GameCube (USA, 1.02) |
| `melee-pc` | **v0.2.2-beta** es con la que se hizo esto. Se configura con CMake y no se compila: lo que este port necesita de ella es la lista de lo que se compila, y cómo |
| MSYS2 con **GCC**, CMake y Ninja | Sin GCC no hay port: es el único que entiende `scalar_storage_order` |
| llvm-mingw | clang y `ld.lld`: el C++ y el enlazado |
| Visual Studio 2022 con la **carga de trabajo de C++ para UWP** | Su entorno `store`, y el `makeappx`/`signtool` del Windows SDK |
| `uwp-dep` | Dawn, SDL3 y lo demás, compilados para UWP |
| SQLite, xxHash y zstd | En código fuente |
| Python 3, Git, una Xbox en modo desarrollador y un certificado | Los guiones, las descargas, la consola y la firma. El certificado lo creas tú |

En [`docs/INSTALL.es.md`](docs/INSTALL.es.md) está la orden que descarga cada cosa, con su versión, y cómo saber que está.

## Cómo va

```powershell
# 1. parchear melee-pc y configurarlo
git -C melee-pc apply C:\melee\melee-xbox\patches\aurora-uwp.patch
cmake -S melee-pc -B melee-pc\build-mingw -G Ninja …

# 2. compilarlo todo para la consola, con los dos compiladores
melee-xbox\tools\construir-uwp.bat

# 3. empaquetar y firmar
py -3 -X utf8 melee-xbox\tools\empaquetar_uwp.py 1.0.0.0

# 4. tu disco, en partes, para el portal de la consola
py -3 -X utf8 melee-xbox\tools\partir_disco.py "tu disco.rvz" partes
```

Paso a paso, con todas las órdenes y el lado de la consola: **[`docs/INSTALL.es.md`](docs/INSTALL.es.md)**.

## Qué hubo que resolver

Siete paquetes en una tarde, cada uno arreglando lo que el anterior destapó; la última fila vino después. El
detalle está en **[`docs/HOW-IT-WORKS.es.md`](docs/HOW-IT-WORKS.es.md)**.

| | Síntoma | Arreglo |
|---|---|---|
| 1 | `FATAL: SDL not built with haptic support`, y la consola vuelve a Dev Home | Ese SDL no trae háptica y el juego pedía todos los subsistemas de golpe |
| 2 | El disco entero (1,06 GiB) da **500** en el Device Portal. En dos partes de 900 MiB, otra vez 500; **en cinco de 250 MiB, sí** | Se parte, y la entrada lo une en el primer arranque |
| 3 | «There is no Memory Card in Slot A» | El `SDL_CreateDirectory` del SDL3 de UWP **no crea las carpetas intermedias**, y la tarjeta va en `<usuario>\USA\Card A` |
| 4 | `_beginthreadex not supported` | Las cabeceras de SDL3 compiladas con MinGW pasan `_beginthreadex`, y el SDL3 de UWP lo rechaza |
| 5 | La **B** cerraba el juego | En la Xbox es también «atrás», y hay que pedir a SDL que la atienda |
| 6 | **Ningún botón respondía** (solo el botón Xbox, que es del sistema) | El SDL3 de UWP trae **apagado** Windows.Gaming.Input, que es la única vía de los mandos en la consola. Una pista, y el registro pasa a decir `Added controller 'Xbox One Game Controller'` |
| 7 | Siete errores de clang, `WinMain` duplicado, `expf` definido dos veces, zlib dos veces y 13 símbolos de MinGW sin resolver | El peaje de mezclar dos compiladores: está todo en la guía |
| 8 | Cuatro minutos preparando los sombreadores, y vuelta a empezar cada vez que la consola se actualizaba | Se guardan con una clave que no depende de la consola, y los preparan cinco hilos en vez de cuatro. En una Series S, de 252 segundos a 73 |

## Cómo se verificó

No leyéndolo. El 2026-12-26 se siguió [`docs/INSTALL.es.md`](docs/INSTALL.es.md) desde una carpeta vacía, con todo descargado
como dice:

| Qué se comprobó | Resultado |
|---|---|
| El parche aplica a una `v0.2.2-beta` limpia | Sí, también con los finales de línea que pone Git para Windows de fábrica |
| Compilar y enlazar | 1 603 archivos, ninguno falló; dos minutos y cuarto en un PC de 24 hilos |
| Lo que sale, contra el juego de las consolas | **El mismo código de máquina**, compilando con las mismas rutas y la misma revisión de GCC. Los 1 048 objetos de GCC son idénticos. De los 555 de clang, 510 también, y los otros 45 solo cambian en sus datos: las rutas de las fuentes, nombres que salen de ellas, la fecha y, en uno, lo que añade un Windows SDK más nuevo |
| El paquete | Sale firmado y con el mismo contenido que el de las consolas, salvo el ejecutable, el nombre, los mosaicos y los sombreadores |
| En una Series S, sin disco | Se instala, se abre y enseña su lanzador. Los sombreadores tardaron 217 segundos la primera vez y 68 la segunda. Con ellos dentro del paquete, como dice [`docs/INSTALL.es.md`](docs/INSTALL.es.md) apartado 8, 71 segundos la primera vez |
| El disco en partes | Unidas otra vez, son el mismo archivo |

**Lo que no se hizo es jugar con ese paquete**: en la consola no había sitio para otra copia del disco. Con el que se ha
jugado es con el de las consolas, que sale del mismo código.

## Créditos y licencia

**Casi nada de lo que hace que esto funcione es nuestro.** Este repositorio es una receta que une el trabajo de otros; sin cualquiera de estas piezas no habría port.

| Qué hace | Quién lo hizo | Licencia |
|---|---|---|
| **[melee](https://github.com/doldecomp/melee)** — decompila *Super Smash Bros. Melee* | the **doldecomp** team | no declara |
| **[melee-pc](https://github.com/999sian/melee-pc)** — lleva esa decompilación al PC, y es lo que corre aquí | **999sian** | no declara |
| **[aurora](https://github.com/encounter/aurora)** — hace de GX de GameCube/Wii, de ventana y de entrada | **Luke Street** (encounter) | MIT, © 2022 |
| **[uwp-dep](https://github.com/worleydl/uwp-dep)** — Dawn, SDL3, nod y dxcompiler **compilados para UWP**: la única razón por la que algo de esto corre en una Xbox | **Daniel Worley** (worleydl); la copia que se usa aquí es la de [XboxEmulationHub](https://github.com/XboxEmulationHub/uwp-dep), con el SDL3 actualizado por **SternXD** | libuwp: zlib, © 2025 |
| **[SDL](https://github.com/libsdl-org/SDL)** — ventana, mando y audio | **Sam Lantinga** and the SDL contributors | zlib |
| **[imgui](https://github.com/ocornut/imgui)** — el menú de opciones dentro del juego | **Omar Cornut** | MIT |
| **[Dawn](https://dawn.googlesource.com/dawn)** — la implementación de WebGPU | **The Dawn & Tint Authors** (Google) | BSD-3-Clause |

Mención especial a **Daniel Worley**: las compilaciones UWP de `uwp-dep` son lo que hace posible este port a Xbox. No las hicimos nosotros, las usamos.

**La receta de empaquetado, las herramientas y esta documentación** son de **Recompilaciones**.

Port y herramientas de **Recompilaciones**. Publicado bajo la [MIT](LICENSE), la licencia de
[Aurora](https://github.com/encounter/aurora) (© 2022 Luke Street), que es el código de terceros que
este repositorio parchea.

*Super Smash Bros. Melee* es © Nintendo / HAL Laboratory. Este proyecto no está afiliado a ellos, ni
a Microsoft, ni a los autores de la decompilación o del port de PC, y no distribuye nada que les
pertenezca. El detalle está en [`NOTICE.es.md`](NOTICE.es.md). Quien tenga derechos puede escribir a
**jajdpmail@gmail.com**.
