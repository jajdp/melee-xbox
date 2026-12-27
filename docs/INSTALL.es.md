# Instalación — de una carpeta vacía al juego corriendo en la consola

*(English: [INSTALL.md](INSTALL.md))*

## 0. Dónde se escribe esto

Todo va en **PowerShell**, en una ventana **normal**: pulsa **Windows**, escribe `powershell` y pulsa **Entrar**.
Deja esa ventana abierta hasta el final, porque los apartados 1 y 3 dejan en ella cosas que usan los siguientes. **No la
abras como administrador**: el certificado del apartado 3 se crea en el almacén de quien ejecuta la orden, y al firmar no
aparecería.

Hay una excepción, y está marcada: dos líneas del apartado 1 se escriben en la ventana de MSYS2.

Las órdenes usan una sola carpeta, `C:\melee`. Si prefieres otra, que sea corta y **sin espacios**.

---

## 1. Qué tiene que haber

| | Cómo saber que está |
|---|---|
| **Git** ([git-scm.com](https://git-scm.com)) | `git --version` contesta |
| **Python 3** ([python.org](https://www.python.org)), con su *py launcher*, que viene marcado | `py -3 --version` contesta con 3.8 o posterior |
| **Visual Studio 2022** (basta la edición Community) con la **carga de trabajo de C++ para UWP**: en el Visual Studio Installer, «Desarrollo de aplicaciones de Windows», con las herramientas de C++ para UWP marcadas | `Test-Path "${env:ProgramFiles(x86)}\Microsoft SDKs\Windows Kits\10\ExtensionSDKs\Microsoft.VCLibs"` contesta `True` |
| **MSYS2** ([msys2.org](https://www.msys2.org)), en `C:\msys64`, que es donde se instala solo | «MSYS2 UCRT64» está en el menú Inicio |
| **Tu propio volcado** de *Super Smash Bros. Melee* (USA, 1.02): `.rvz`, `.iso`, `.gcm` o `.ciso` | En el [README](https://github.com/999sian/melee-pc#readme) del propio `melee-pc` están su tamaño y su huella |
| **Una Xbox Series X o Series S en modo desarrollador**, con el Device Portal activado en Dev Home | `https://<ip de la consola>:11443` abre en un navegador |

También hacen falta unos 4 GB libres en el PC. En la consola, el doble de lo que ocupe tu disco: sube en partes y el juego
las une allí.

**En la ventana «MSYS2 UCRT64»** —no en PowerShell— instala GCC, CMake y Ninja. Si la primera línea cierra la ventana,
es normal: vuelve a abrirla y sigue con la segunda.

```bash
pacman -Syu
pacman -S --needed mingw-w64-ucrt-x86_64-{gcc,cmake,ninja,sqlite3,xxhash,zstd}
```

**Y ahora, en PowerShell**, todo lo demás:

```powershell
New-Item -ItemType Directory -Force C:\melee\deps, C:\melee\work | Out-Null
cd C:\melee
git clone https://github.com/jajdp/melee-xbox.git

# clang y ld.lld: llvm-mingw 20260616 (LLVM 22.1.8)
curl.exe -L -o llvm-mingw.zip https://github.com/mstorsjo/llvm-mingw/releases/download/20260616/llvm-mingw-20260616-ucrt-x86_64.zip
tar -xf llvm-mingw.zip
Rename-Item llvm-mingw-20260616-ucrt-x86_64 llvm-mingw

# tres bibliotecas, en código fuente
curl.exe -L -o sqlite.zip https://www.sqlite.org/2026/sqlite-amalgamation-3510300.zip
tar -xf sqlite.zip -C deps
Rename-Item deps\sqlite-amalgamation-3510300 sqlite3
git clone -q --depth 1 --branch v0.8.3 https://github.com/Cyan4973/xxHash.git deps\xxhash
git clone -q --depth 1 --branch v1.5.7 https://github.com/facebook/zstd.git deps\zstd

# Dawn, SDL3 y lo demás, ya compilado para UWP
git clone -q https://github.com/XboxEmulationHub/uwp-dep.git
git -C uwp-dep checkout -q ae39aa004ae127bd00f8262d28b401f8e4ed8728
```

⚠ Esa última línea importa: un `uwp-dep` posterior trae otro SDL3, y con ese no se ha compilado ni probado.

Ahora diles a los guiones dónde está todo:

```powershell
$env:MELEE_SRC     = "C:\melee\melee-pc"        # el port del juego a PC (apartado 2)
$env:MELEE_TRABAJO = "C:\melee\work"            # donde van los registros y el paquete
$env:MELEE_TOOLKIT = "C:\melee\llvm-mingw\bin"  # clang y ld.lld
$env:MELEE_MSYS    = "C:\msys64\ucrt64"         # GCC
$env:MELEE_DEPS    = "C:\melee\deps"            # sqlite3, xxhash y zstd
$env:MELEE_UWP_DEP = "C:\melee\uwp-dep"         # Dawn, SDL3…
```

Duran lo que dure la ventana. Si falta una o apunta a otro sitio, los guiones se detienen y dicen cuál.

---

## 2. El port de PC, el parche y su configuración

```powershell
git clone -q https://github.com/999sian/melee-pc.git
git -C melee-pc checkout -q v0.2.2-beta
git -C melee-pc apply C:\melee\melee-xbox\patches\aurora-uwp.patch
```

Si la última línea no dice nada, el parche está puesto. Solo toca Aurora, la biblioteca gráfica, que es MIT. **No se cambia
ningún archivo del propio `melee-pc`.**

Después se configura, que descarga unos 200 MB y tarda uno o dos minutos:

```powershell
$env:PATH = "C:\msys64\ucrt64\bin;$env:PATH"
cmake -S melee-pc -B melee-pc\build-mingw -G Ninja -DCMAKE_BUILD_TYPE=Release `
  -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DCMAKE_C_COMPILER=gcc -DCMAKE_CXX_COMPILER=g++ `
  -DCMAKE_CXX_FLAGS="-DUSE_BCRYPT"
```

Termina con `Build files have been written to`. No se ha compilado nada, ni falta que hace: lo único que este port saca de
ahí es `compile_commands.json`, la lista de todo lo que se compila y cómo.

Conviene probar antes tu disco en el PC, con la versión que
[publica](https://github.com/999sian/melee-pc/releases) el propio proyecto: si ahí no va, en la consola tampoco.

---

## 3. Tu certificado, y tu nombre en el paquete

La consola solo instala paquetes firmados, y acepta uno que firmes tú. El certificado se crea **una sola vez**; cambia
`Tu Nombre` por lo que quieras:

```powershell
$cert = New-SelfSignedCertificate -Type Custom -Subject "CN=Tu Nombre" -KeyUsage DigitalSignature `
  -FriendlyName "UWP dev" -CertStoreLocation "Cert:\CurrentUser\My" `
  -TextExtension @("2.5.29.37={text}1.3.6.1.5.5.7.3.3", "2.5.29.19={text}")
$env:MELEE_CERT = $cert.Thumbprint
$env:MELEE_CERT
```

Escribe la huella, 40 caracteres. La próxima vez, o si ya tenías uno, no hace falta crear otro:
`$env:MELEE_CERT = (Get-ChildItem Cert:\CurrentUser\My | Where-Object Subject -eq "CN=Tu Nombre").Thumbprint`.

Ahora abre `C:\melee\melee-xbox\package\Package.appxmanifest` con un editor de texto y cambia los dos `CHANGE-ME` que hay
debajo del comentario:

| Dónde | Qué poner |
|---|---|
| `Name="CHANGE-ME-Melee"` | El nombre interno del paquete: letras, números y guiones, sin espacios |
| `<PublisherDisplayName>` | El nombre que ve la gente |

Deja `@VERSION@` y `@PUBLISHER@` como están: los rellena el empaquetador.

⚠ Elige `Name` una vez y no lo toques más, y firma siempre con el mismo certificado. Así reconoce la consola el juego, y de
eso cuelga su carpeta de datos, donde viven tu disco y tus partidas.

---

## 4. Compilar

```powershell
C:\melee\melee-xbox\tools\construir-uwp.bat
```

Compila 1 603 archivos, 1 048 con GCC y 555 con clang, y los enlaza. Tardó **dos minutos y cuarto** en un PC de 24 hilos. Ha
acabado cuando dice `ENLAZA:` y la ruta de `melee.exe`.

Si lo ejecutas otra vez, solo compila lo que haya cambiado.

---

## 5. Empaquetar y firmar

```powershell
py -3 -X utf8 C:\melee\melee-xbox\tools\empaquetar_uwp.py 1.0.0.0
```

Deja dos archivos en `C:\melee\work\salida`: el paquete, `melee-xbox_1.0.0.0_x64.msix`, y
`Microsoft.VCLibs.x64.14.00.appx`, que la consola necesita la primera vez.

- Los mosaicos salen de color liso. [`ASSETS.es.md`](ASSETS.es.md) explica cómo poner los tuyos.
- Avisa de que no hay sombreadores compilados. Es normal la primera vez: apartado 8.
- **Sube la versión en cada paquete nuevo**, `1.0.0.1` y así: la consola no cambia un paquete por otro con el mismo número.

---

## 6. Instalarlo en la consola

1. En la consola, inicia sesión con un usuario. Si no hay nadie, el paquete se instala y luego no se abre nada.
2. En un navegador de tu PC, abre el **Device Portal**: `https://<ip de la consola>:11443`, con el usuario y la contraseña de
   Dev Home. El navegador avisa de que el certificado no es de confianza: es el de la propia consola, así que sigue adelante.
3. **Add** → elige el `.msix` → **Next** → elige `Microsoft.VCLibs.x64.14.00.appx` → **Start**.
4. **Abre el juego una vez y ciérralo.** Enseña su lanzador, con `No disc selected`. Esa primera vez es la que crea su
   carpeta de datos.

---

## 7. El disco, en partes

El disco no va dentro del paquete: se sube a la carpeta de datos de la app, y en partes, porque el portal no se lo traga
entero. Esto se probó, no se supuso:

| Cómo se subió | Qué contestó el portal |
|---|---|
| Entero, 1,06 GiB | Error 500 |
| En partes de 900 MiB | Error 500 |
| **En partes de 250 MiB** | **Bien** |

```powershell
py -3 -X utf8 C:\melee\melee-xbox\tools\partir_disco.py "C:\ruta\a\tu\disco.rvz" C:\melee\partes
```

Deja `melee.rvz.parte1`, `melee.rvz.parte2` y así. En el portal, **File explorer** → `LocalAppData` → el paquete →
`LocalState`, y sube todos los archivos de `C:\melee\partes`, tal cual y sin comprimirlos. Luego abre el juego: une las
partes, que lleva un momento, y arranca.

Cuando ya funcione, las partes se pueden borrar desde el portal, una por una: solo se usa el disco unido, `melee.rvz`.

---

## 8. Los sombreadores: por qué el primer arranque es lento

El juego conoce de antemano unas 6 000 configuraciones de sombreadores, y las prepara por detrás mientras tú ya estás en los
menús. Hasta que acaba, una pelea puede dar algún tirón.

**La primera vez de todas** tiene que compilarlos: tres minutos y medio en una Series S. Deja el juego abierto hasta entonces,
aunque sea sin disco, y ya está hecho. **A partir de ahí quedan guardados en la consola** y tarda poco más de un minuto: de 68 a
78 segundos en una Series S y 71,5 en una Series X. Ya no dependen de la versión del sistema de la consola.
[`HOW-IT-WORKS.es.md`](HOW-IT-WORKS.es.md) explica qué se guarda y qué no se puede.

También puedes meterlos dentro del paquete, ya compilados, y entonces la primera vez también es rápida. Solo merece la pena si
tienes más de una consola, o si cuentas con desinstalar el juego: lo guardado se va con él.

1. Abre el juego y déjalo hasta que `LocalState\melee.log` diga `Known pipelines ready`.
2. Ciérralo. En el **File explorer** del portal, baja `dawn_cache.db` y `dawn_cache.db-wal`, de `LocalState\melee-pc`, a una
   carpeta para ellos solos, por ejemplo `C:\melee\sombreadores`.
3. Haz el archivo que va en el paquete, y vuelve a empaquetar con una versión mayor:

```powershell
py -3 -X utf8 C:\melee\melee-xbox\tools\semilla_dawn.py C:\melee\sombreadores
py -3 -X utf8 C:\melee\melee-xbox\tools\empaquetar_uwp.py 1.0.0.1
```

Instala ese paquete encima. No está atado a la consola de la que salió: se usó en una Series S una sacada de una Series X.

---

## 9. Actualizarlo y quitarlo

**Para actualizar**, instala encima un paquete con una versión mayor, sin desinstalar. El disco y tus partidas se quedan.

⚠ **Desinstalar se lleva tus partidas y tu disco**, porque los dos viven en la carpeta de datos del paquete. Bájalos antes con
el **File explorer**: la tarjeta de memoria está en `LocalState\melee-pc`.

---

## 10. Cuando algo sale mal

| Lo que ves | Qué es |
|---|---|
| `falta la variable de entorno MELEE_…` | Esa variable no está puesta: se cerró la ventana, o es otra (apartado 1) |
| `… apunta a algo que no es …` | Esa variable apunta a otra carpeta (apartado 1) |
| `error: patch failed` | `melee-pc` no está en `v0.2.2-beta`, o ya estaba parcheado (apartado 2) |
| `no existe …compile_commands.json` | Falta la configuración del apartado 2, o se quedó a medias |
| `vcvarsall x64 store no cargo el entorno` | No está instalada la carga de trabajo de C++ para UWP (apartado 1) |
| `lleva todavía algún CHANGE-ME` | Falta tu nombre en el manifiesto (apartado 3) |
| `falta la huella de tu certificado` | `$env:MELEE_CERT` está vacía (apartado 3) |
| `ese certificado no está en el almacén de tu usuario` | El certificado se creó como administrador, o la huella es de otro (apartado 3) |
| El paquete se instala y no se abre nada | No hay nadie con la sesión iniciada en la consola |
| El portal contesta 500 al subir el disco | Tiene que ir en partes de 250 MiB (apartado 7) |
| Se abre y no encuentra el disco | Las partes no están en el propio `LocalState`, o falta alguna |
| Cualquier otra cosa | `LocalState\melee-salida.txt` y `LocalState\melee.log` dicen hasta dónde llegó |
