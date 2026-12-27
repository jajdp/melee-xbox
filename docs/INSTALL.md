# Install — from an empty folder to the game running on the console

*(Español: [INSTALL.es.md](INSTALL.es.md))*

## 0. Where to type this

Everything goes in **PowerShell**, in a **normal** window: press **Windows**, type `powershell` and press
**Enter**. Leave that window open until the end, because sections 1 and 3 leave things in it that the later ones
use. **Do not run it as administrator**: the certificate of section 3 is created in the store of whoever runs the
command, and signing would not find it.

There is one exception, and it is marked: two lines of section 1 are typed in the MSYS2 window.

The commands use one folder, `C:\melee`. If you prefer another, keep it short and **with no spaces**.

---

## 1. What has to be there

| | How to know it is there |
|---|---|
| **Git** ([git-scm.com](https://git-scm.com)) | `git --version` answers |
| **Python 3** ([python.org](https://www.python.org)), with its *py launcher*, which comes ticked | `py -3 --version` answers with 3.8 or later |
| **Visual Studio 2022** (Community is enough) with the **C++ UWP workload**: in the Visual Studio Installer, "Windows application development", with the C++ tools for UWP ticked | `Test-Path "${env:ProgramFiles(x86)}\Microsoft SDKs\Windows Kits\10\ExtensionSDKs\Microsoft.VCLibs"` answers `True` |
| **MSYS2** ([msys2.org](https://www.msys2.org)), in `C:\msys64`, which is where it installs itself | "MSYS2 UCRT64" is in the Start menu |
| **Your own dump** of *Super Smash Bros. Melee* (USA, 1.02): `.rvz`, `.iso`, `.gcm` or `.ciso` | `melee-pc`'s own [README](https://github.com/999sian/melee-pc#readme) has its size and its hash |
| **An Xbox Series X or Series S in Developer Mode**, with the Device Portal turned on in Dev Home | `https://<console ip>:11443` opens in a browser |

You also need some 4 GB free on the PC. On the console, twice what your disc takes: it goes up in parts and the game
joins them there.

**In the "MSYS2 UCRT64" window** — not in PowerShell — install GCC, CMake and Ninja. If the first line closes the
window, that is normal: open it again and go on with the second.

```bash
pacman -Syu
pacman -S --needed mingw-w64-ucrt-x86_64-{gcc,cmake,ninja,sqlite3,xxhash,zstd}
```

**And now, in PowerShell**, everything else:

```powershell
New-Item -ItemType Directory -Force C:\melee\deps, C:\melee\work | Out-Null
cd C:\melee
git clone https://github.com/jajdp/melee-xbox.git

# clang and ld.lld: llvm-mingw 20260616 (LLVM 22.1.8)
curl.exe -L -o llvm-mingw.zip https://github.com/mstorsjo/llvm-mingw/releases/download/20260616/llvm-mingw-20260616-ucrt-x86_64.zip
tar -xf llvm-mingw.zip
Rename-Item llvm-mingw-20260616-ucrt-x86_64 llvm-mingw

# three libraries, as source
curl.exe -L -o sqlite.zip https://www.sqlite.org/2026/sqlite-amalgamation-3510300.zip
tar -xf sqlite.zip -C deps
Rename-Item deps\sqlite-amalgamation-3510300 sqlite3
git clone -q --depth 1 --branch v0.8.3 https://github.com/Cyan4973/xxHash.git deps\xxhash
git clone -q --depth 1 --branch v1.5.7 https://github.com/facebook/zstd.git deps\zstd

# Dawn, SDL3 and the rest, already built for UWP
git clone -q https://github.com/XboxEmulationHub/uwp-dep.git
git -C uwp-dep checkout -q ae39aa004ae127bd00f8262d28b401f8e4ed8728
```

⚠ That last line matters: a later `uwp-dep` carries another SDL3, and this was neither built nor tested with it.

Now tell the scripts where everything is:

```powershell
$env:MELEE_SRC     = "C:\melee\melee-pc"        # the game's port for PC (section 2)
$env:MELEE_TRABAJO = "C:\melee\work"            # where the logs and the package go
$env:MELEE_TOOLKIT = "C:\melee\llvm-mingw\bin"  # clang and ld.lld
$env:MELEE_MSYS    = "C:\msys64\ucrt64"         # GCC
$env:MELEE_DEPS    = "C:\melee\deps"            # sqlite3, xxhash and zstd
$env:MELEE_UWP_DEP = "C:\melee\uwp-dep"         # Dawn, SDL3…
```

They last as long as the window does. If one is missing or points at the wrong place, the scripts stop and say which.
Their messages are in Spanish; section 10 says what the important ones mean.

---

## 2. The PC port, the patch, and its configuration

```powershell
git clone -q https://github.com/999sian/melee-pc.git
git -C melee-pc checkout -q v0.2.2-beta
git -C melee-pc apply C:\melee\melee-xbox\patches\aurora-uwp.patch
```

If the last line says nothing, the patch is in. It only touches Aurora, the graphics library, which is MIT. **No file
of `melee-pc` itself is changed.**

Then configure it, which downloads some 200 MB and takes a minute or two:

```powershell
$env:PATH = "C:\msys64\ucrt64\bin;$env:PATH"
cmake -S melee-pc -B melee-pc\build-mingw -G Ninja -DCMAKE_BUILD_TYPE=Release `
  -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DCMAKE_C_COMPILER=gcc -DCMAKE_CXX_COMPILER=g++ `
  -DCMAKE_CXX_FLAGS="-DUSE_BCRYPT"
```

It ends with `Build files have been written to`. Nothing has been compiled, and it does not have to be: all this port
needs out of it is `compile_commands.json`, the list of everything that gets compiled and how.

It is worth trying your disc on the PC first, with the version the project itself
[publishes](https://github.com/999sian/melee-pc/releases): if it does not run there, it will not run on the console.

---

## 3. Your certificate, and your name in the package

The console only installs signed packages, and it accepts one you sign yourself. Create the certificate **once**;
change `Your Name` to what you like:

```powershell
$cert = New-SelfSignedCertificate -Type Custom -Subject "CN=Your Name" -KeyUsage DigitalSignature `
  -FriendlyName "UWP dev" -CertStoreLocation "Cert:\CurrentUser\My" `
  -TextExtension @("2.5.29.37={text}1.3.6.1.5.5.7.3.3", "2.5.29.19={text}")
$env:MELEE_CERT = $cert.Thumbprint
$env:MELEE_CERT
```

It prints the thumbprint, 40 characters. Next time, or if you already had one, there is no need to create another:
`$env:MELEE_CERT = (Get-ChildItem Cert:\CurrentUser\My | Where-Object Subject -eq "CN=Your Name").Thumbprint`.

Now open `C:\melee\melee-xbox\package\Package.appxmanifest` in a text editor and change the two `CHANGE-ME` below the
comment:

| Where | What to put |
|---|---|
| `Name="CHANGE-ME-Melee"` | The internal name of the package: letters, digits and dashes, no spaces |
| `<PublisherDisplayName>` | The name people see |

Leave `@VERSION@` and `@PUBLISHER@` as they are: the packer fills them in.

⚠ Choose `Name` once and leave it alone, and always sign with the same certificate. That is how the console
recognises the game, and its data folder — your disc and your saves — hangs off it.

---

## 4. Build

```powershell
C:\melee\melee-xbox\tools\construir-uwp.bat
```

It compiles 1,603 files, 1,048 with GCC and 555 with clang, and links them. It took **two minutes and a quarter** on a
24-thread PC. It is done when it says `ENLAZA:` and the path of `melee.exe`.

If you run it again, it only compiles what has changed.

---

## 5. Package and sign

```powershell
py -3 -X utf8 C:\melee\melee-xbox\tools\empaquetar_uwp.py 1.0.0.0
```

It leaves two files in `C:\melee\work\salida`: the package, `melee-xbox_1.0.0.0_x64.msix`, and
`Microsoft.VCLibs.x64.14.00.appx`, which the console needs the first time.

- The tiles come out in a plain colour. [`ASSETS.md`](ASSETS.md) says how to put your own.
- It warns that there are no compiled shaders. That is normal the first time: section 8.
- **Raise the version for every new package**, `1.0.0.1` and so on: the console does not swap a package for another
  with the same number.

---

## 6. Install it on the console

1. On the console, sign in with a user. With nobody signed in, the package installs and then nothing opens.
2. In a browser on your PC, open the **Device Portal**: `https://<console ip>:11443`, with the user and the password of
   Dev Home. The browser warns that the certificate is not trusted: it is the console's own, so go on.
3. **Add** → choose the `.msix` → **Next** → choose `Microsoft.VCLibs.x64.14.00.appx` → **Start**.
4. **Open the game once and close it.** It shows its launcher, with `No disc selected`. That first time is what creates
   its data folder.

---

## 7. The disc, in parts

The disc does not go inside the package: it is uploaded to the app's data folder, and in parts, because the portal
does not swallow it whole. This was tried, not assumed:

| How it was uploaded | What the portal answered |
|---|---|
| Whole, 1.06 GiB | Error 500 |
| In parts of 900 MiB | Error 500 |
| **In parts of 250 MiB** | **Fine** |

```powershell
py -3 -X utf8 C:\melee\melee-xbox\tools\partir_disco.py "C:\path\to\your\disc.rvz" C:\melee\parts
```

It leaves `melee.rvz.parte1`, `melee.rvz.parte2` and so on. In the portal, **File explorer** → `LocalAppData` → the package
→ `LocalState`, and upload every file in `C:\melee\parts`, as they are and without zipping them. Then open the game: it
joins the parts, which takes a moment, and starts.

Once it runs, the parts can be deleted from the portal, one by one: only the joined disc, `melee.rvz`, is used.

---

## 8. The shaders: why the first start is slow

The game knows some 6,000 shader configurations in advance, and it prepares them in the background while you are
already in the menus. Until it finishes, a fight can stutter now and then.

**The very first time**, it has to compile them all: three and a half minutes on a Series S. Leave the game open until then,
even without a disc, and it is done. **From then on they are saved on the console** and it takes a little over a minute: 68
to 78 seconds on a Series S and 71.5 on a Series X. They no longer depend on the version of the console's system.
[`HOW-IT-WORKS.md`](HOW-IT-WORKS.md) explains what is saved and what cannot be.

You can also put them inside the package, already compiled, and then the first time is fast too. It is only worth it if
you have more than one console, or if you expect to uninstall the game: what is saved goes with it.

1. Open the game and leave it until `LocalState\melee.log` says `Known pipelines ready`.
2. Close it. In the portal's **File explorer**, download `dawn_cache.db` and `dawn_cache.db-wal`, from
   `LocalState\melee-pc`, into a folder of their own, for example `C:\melee\shaders`.
3. Make the file that goes in the package, and package again with a higher version:

```powershell
py -3 -X utf8 C:\melee\melee-xbox\tools\semilla_dawn.py C:\melee\shaders
py -3 -X utf8 C:\melee\melee-xbox\tools\empaquetar_uwp.py 1.0.0.1
```

Install that package on top. It is not tied to the console it came from: one taken from a Series X was used on a Series S.

---

## 9. Updating it, and removing it

**To update**, install a package with a higher version on top, without uninstalling. The disc and your saves stay.

⚠ **Uninstalling takes your saves and your disc with it**, because both live in the package's data folder. Download them
first with the **File explorer**: the memory card is in `LocalState\melee-pc`.

---

## 10. When something goes wrong

| What you see | What it is |
|---|---|
| `falta la variable de entorno MELEE_…` | That variable is not set: the window was closed, or it is another one (section 1) |
| `… apunta a algo que no es …` | That variable points at the wrong folder (section 1) |
| `error: patch failed` | `melee-pc` is not at `v0.2.2-beta`, or it was already patched (section 2) |
| `no existe …compile_commands.json` | The configuration of section 2 is missing, or it stopped halfway |
| `vcvarsall x64 store no cargo el entorno` | The C++ UWP workload is not installed (section 1) |
| `lleva todavía algún CHANGE-ME` | Your name is missing in the manifest (section 3) |
| `falta la huella de tu certificado` | `$env:MELEE_CERT` is empty (section 3) |
| `ese certificado no está en el almacén de tu usuario` | The certificate was created as administrator, or the thumbprint is another one (section 3) |
| The package installs and nothing opens | Nobody is signed in on the console |
| The portal answers 500 when uploading the disc | It has to go in parts of 250 MiB (section 7) |
| It opens and does not find the disc | The parts are not in `LocalState` itself, or one is missing |
| Anything else | `LocalState\melee-salida.txt` and `LocalState\melee.log` say how far it got |
