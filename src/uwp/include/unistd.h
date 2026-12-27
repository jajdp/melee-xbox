/* unistd.h para la parte de melee-xbox que compila clang (melee-xbox, Recompilaciones).
 *
 * src/pc/file_cache.cpp lo incluye siempre, y con el ABI de MSVC no existe. De él solo usa
 * sysconf, y no en Windows; lo que sí le falta son S_ISDIR y S_ISREG, que el sys/stat.h de MSVC no
 * define. Con esto ese archivo compila sin tocarlo.
 *
 * GCC no ve esta carpeta: MinGW trae su propio unistd.h, y ese sí hace falta. */
#ifndef MELEE_UWP_UNISTD_H
#define MELEE_UWP_UNISTD_H

#include <sys/stat.h>

#ifndef S_ISDIR
#define S_ISDIR(m) (((m) & _S_IFMT) == _S_IFDIR)
#endif
#ifndef S_ISREG
#define S_ISREG(m) (((m) & _S_IFMT) == _S_IFREG)
#endif

#endif
