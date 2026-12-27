/* Opciones de FreeType para la consola (melee-xbox, Recompilaciones).
 *
 * Se incluye primero el ftoption.h de verdad y se cambian dos cosas:
 *   - bzip2, fuera: es de MSYS2, y en el paquete no hay ninguno;
 *   - zlib, el de fuera y no la copia de FreeType: nod.lib ya lleva uno dentro, y dos chocan al
 *     enlazar. */
#include_next <freetype/config/ftoption.h>

#undef FT_CONFIG_OPTION_USE_BZIP2

#ifndef FT_CONFIG_OPTION_SYSTEM_ZLIB
#define FT_CONFIG_OPTION_SYSTEM_ZLIB
#endif
