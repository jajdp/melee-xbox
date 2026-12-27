# Super Smash Bros. Melee on Xbox — the UWP port

How to take the PC port of *Super Smash Bros. Melee* (GameCube, 2001) —
[`999sian/melee-pc`](https://github.com/999sian/melee-pc), on top of
[doldecomp](https://github.com/doldecomp/melee)'s decompilation — and run it **on an Xbox Series X or
Series S in Developer Mode**, as a UWP package you build and sign yourself.

*(Español: [README.es.md](README.es.md))*

It is not a theory: the game boots, reads the disc, creates the memory card, **plays with a
controller**, and runs at **59.86 FPS on average** (measured over a four-minute four-CPU match).

## Which console this was tested on

**An Xbox Series X and an Xbox Series S**, both in Developer Mode.

- **Series X** — where it was built and measured. Any figure here that does not name a console comes
  from this one.
- **Series S** — played with a controller in December 2026, and **it runs well**: the same package, with
  nothing changed for this console. Over a session of four and a half minutes, the game's own log gives
  **59.8 FPS** on average, leaving out the start-up.

## What makes this port unusual: two compilers

The game's code describes the disc's data with `scalar_storage_order("big-endian")`, an extension
**only GCC implements**. A UWP app is built with the MSVC ABI, by clang or by Microsoft's compiler, and
neither of them has it.

The way out is using **two compilers at once**, which is what `tools/construir_uwp.py` does: it walks
the `compile_commands.json` CMake writes for the desktop version and sends each command to one or the
other.

| Compiler | What it compiles | Objects |
|---|---|---|
| **GCC** (MSYS2 UCRT64) | The game's C, Aurora's matrix maths and the executable's own `.c` files | 1 048 |
| **clang** (llvm-mingw, `--target=x86_64-pc-windows-msvc`, `WINAPI_FAMILY_APP`) | The C++ (Aurora, RmlUi, abseil, imgui, fmt), freetype, sqlite3, xxhash, zstd and the port's own UWP layer | 555 |

It then archives one `.lib` per target — 226 — and links with `ld.lld` in `/appcontainer` mode, at a
**fixed base of `0x10000000`, with no ASLR and no high entropy**, because the game keeps disc
pointers in 32-bit slots and everything it references has to live below 4 GB.

## What this repository is, and is not

**A recipe and the tools that apply it**, applied to your own checkout of `melee-pc`.

There is no **disc, no game data, no executable, no `.msix`, no tiles, no compiled shaders and none
of the UWP libraries** (Dawn, SDL3, `libuwp`) here — those are other people's binaries.

And there is a split worth understanding, because it is what decides what can be published:

| | |
|---|---|
| **Aurora** (MIT, © 2022 Luke Street) | Its **eight** files ship as an applicable patch: `patches/aurora-uwp.patch` |
| **`melee-pc`** (no license) | **None of its files is changed, and none of them is here.** What a packaged app lacks is supplied from outside: [`docs/HOW-IT-WORKS.md`](docs/HOW-IT-WORKS.md) |
| **The UWP layer and the tooling** (first-party) | All of it: the WinRT entry point, the MinGW CRT shim, two headers, the build translator, the packer, the one that puts the shaders in the package and the disc splitter |

## What you need first

| | |
|---|---|
| Your own dump | Of your copy of *Melee* for GameCube (USA, 1.02) |
| `melee-pc` | **v0.2.2-beta** is what this was done with. It is configured with CMake and not compiled: what this port needs from it is the list of what gets compiled, and how |
| MSYS2 with **GCC**, CMake and Ninja | Without GCC there is no port: it is the only one that understands `scalar_storage_order` |
| llvm-mingw | clang and `ld.lld`: the C++ and the link |
| Visual Studio 2022 with the **C++ UWP workload** | Its `store` environment, and `makeappx`/`signtool` from the Windows SDK |
| `uwp-dep` | Dawn, SDL3 and the rest, built for UWP |
| SQLite, xxHash and zstd | As source |
| Python 3, Git, an Xbox in Developer Mode and a certificate | The scripts, the downloads, the console and signing. You create the certificate yourself |

[`docs/INSTALL.md`](docs/INSTALL.md) has the command that downloads each one, with its version, and how to know it is
there.

## How it goes

```powershell
# 1. patch melee-pc and configure it
git -C melee-pc apply C:\melee\melee-xbox\patches\aurora-uwp.patch
cmake -S melee-pc -B melee-pc\build-mingw -G Ninja …

# 2. compile it all for the console, with the two compilers
melee-xbox\tools\construir-uwp.bat

# 3. package and sign
py -3 -X utf8 melee-xbox\tools\empaquetar_uwp.py 1.0.0.0

# 4. your disc, in parts, for the console's portal
py -3 -X utf8 melee-xbox\tools\partir_disco.py "your disc.rvz" parts
```

Step by step, with every command and the console side: **[`docs/INSTALL.md`](docs/INSTALL.md)**
([en español](docs/INSTALL.es.md)).

## What it had to solve

Seven packages in one evening, each fixing what the previous one uncovered; the last row came later. The
detail is in **[`docs/HOW-IT-WORKS.md`](docs/HOW-IT-WORKS.md)**.

| | Symptom | Fix |
|---|---|---|
| 1 | `FATAL: SDL not built with haptic support`, and the console returns to Dev Home | That SDL has no haptics and the game asked for every subsystem at once |
| 2 | The whole disc (1.06 GiB) gives **500** on the Device Portal. In two 900 MiB parts, 500 again; **in five 250 MiB parts, it works** | It goes up split, and the entry point joins it on first boot |
| 3 | "There is no Memory Card in Slot A" | UWP SDL3's `SDL_CreateDirectory` **does not create intermediate folders**, and the card lives in `<user>\USA\Card A` |
| 4 | `_beginthreadex not supported` | SDL3's headers compiled with MinGW pass `_beginthreadex`, and UWP SDL3 rejects it |
| 5 | **B** closed the game | On an Xbox it is also "back", and SDL has to be asked to handle it |
| 6 | **No button responded** (only the Xbox button, which is the system's) | UWP SDL3 ships Windows.Gaming.Input **switched off**, and that is the only route controllers take on a console. One hint, and the log starts saying `Added controller 'Xbox One Game Controller'` |
| 7 | Seven clang errors, a duplicate `WinMain`, `expf` defined twice, zlib twice, and 13 unresolved MinGW symbols | The toll for mixing two compilers: it is all in the guide |
| 8 | Four minutes preparing the shaders, and all over again whenever the console updated itself | They are saved under a key that does not depend on the console, and five threads prepare them instead of four. On a Series S, from 252 seconds to 73 |

## How it was verified

Not by reading it. On 2026-12-26 [`docs/INSTALL.md`](docs/INSTALL.md) was followed from an empty folder, with everything
downloaded as it says:

| What was checked | Result |
|---|---|
| The patch applies to a clean `v0.2.2-beta` | Yes, also with the line endings Git for Windows uses out of the box |
| Compiling and linking | 1,603 files, none failed; two minutes and a quarter on a 24-thread PC |
| What comes out, against the game on the consoles | **The same machine code**, compiling with the same paths and the same revision of GCC. The 1,048 objects from GCC are identical. Of the 555 from clang, 510 are too, and the other 45 differ only in their data: the paths of the sources, names made out of them, the date and, in one, what a newer Windows SDK adds |
| The package | It comes out signed, with the same contents as the one on the consoles except for the executable, the name, the tiles and the shaders |
| On a Series S, without a disc | It installs, opens and shows its launcher. The shaders took 217 seconds the first time and 68 the second. With them inside the package, as [`docs/INSTALL.md`](docs/INSTALL.md) section 8 says, 71 seconds the first time |
| The disc in parts | Put together again, they are the same file |

**What was not done is playing with that package**: there was no room on the console for a second copy of the disc. The
one that has been played is the one on the consoles, which comes from the same code.

## Credits and license

**Almost none of what makes this work is ours.** This repository is a recipe that glues together other people's work; without any one of these pieces there would be no port at all.

| What it does | Who made it | License |
|---|---|---|
| **[melee](https://github.com/doldecomp/melee)** — decompiles *Super Smash Bros. Melee* | the **doldecomp** team | none declared |
| **[melee-pc](https://github.com/999sian/melee-pc)** — takes that decompilation to the PC, and is what runs here | **999sian** | none declared |
| **[aurora](https://github.com/encounter/aurora)** — stands in for the GameCube/Wii GX, the window and input | **Luke Street** (encounter) | MIT, © 2022 |
| **[uwp-dep](https://github.com/worleydl/uwp-dep)** — Dawn, SDL3, nod and dxcompiler **built for UWP** — the single reason any of this runs on an Xbox | **Daniel Worley** (worleydl); the copy used here is [XboxEmulationHub's](https://github.com/XboxEmulationHub/uwp-dep), with the SDL3 updated by **SternXD** | libuwp: zlib, © 2025 |
| **[SDL](https://github.com/libsdl-org/SDL)** — window, input and audio | **Sam Lantinga** and the SDL contributors | zlib |
| **[imgui](https://github.com/ocornut/imgui)** — the in-game options overlay | **Omar Cornut** | MIT |
| **[Dawn](https://dawn.googlesource.com/dawn)** — the WebGPU implementation | **The Dawn & Tint Authors** (Google) | BSD-3-Clause |

Special mention to **Daniel Worley**: the UWP builds in `uwp-dep` are what make an Xbox port of this possible. We did not build them, we used them.

**The packaging recipe, the tooling and this documentation** are by **Recompilaciones**.

Port and tooling by **Recompilaciones**. Released under the [MIT](LICENSE), the license of
[Aurora](https://github.com/encounter/aurora) (© 2022 Luke Street), which is the third-party code
this repository patches.

*Super Smash Bros. Melee* is © Nintendo / HAL Laboratory. This project is not affiliated with them,
with Microsoft, or with the authors of the decompilation or the PC port, and distributes nothing
that belongs to them. The detail is in [`NOTICE.md`](NOTICE.md). Rights holders:
**jajdpmail@gmail.com**.
