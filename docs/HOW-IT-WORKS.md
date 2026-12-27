# How it works, and why each piece is there

*(Español: [HOW-IT-WORKS.es.md](HOW-IT-WORKS.es.md))*

## The real obstacle: the compiler

The game's code describes the disc's data with `scalar_storage_order("big-endian")`, a GCC extension
**no other compiler implements**. And a UWP app is built with the MSVC ABI, with clang or with Microsoft's
compiler, because that is what the "store" CRT and the App Container linker understand.

For months that closed the road. The way out was not choosing: it was **using both compilers at
once**, each on what it can do.

| Compiler | What it compiles | Objects |
|---|---|---|
| **GCC** (MSYS2 UCRT64) | The game's C, Aurora's matrix maths and the executable's `.c` files | 1 048 |
| **clang** (llvm-mingw, `--target=x86_64-pc-windows-msvc`, `WINAPI_FAMILY_APP`) | All the C++ (Aurora, RmlUi, abseil, imgui, fmt), freetype, sqlite3, xxhash, zstd and the UWP layer | 555 |

`tools/construir_uwp.py` walks the `compile_commands.json` that CMake writes when it configures the desktop
version — which never has to be compiled — and translates each command to one of the two. It then archives one `.lib` per target — 226 — and links with
`ld.lld -flavor link` in `/appcontainer` mode.

**And the link has odd conditions**, which belong to the game and not to the port: a fixed base of
`0x10000000`, `/dynamicbase:no`, `/highentropyva:no` and `/force:multiple`. The first three because
the game keeps disc pointers in **32-bit** slots: everything it references has to live below 4 GB,
and the GameCube's MEM1 is reserved at a specific address. The fourth because `expf` and friends are
defined twice, in `libgcc` and in the CRT.

## The toll for mixing two compilers

What came up at link time, in the order it came up:

| | What happened |
|---|---|
| Duplicate `WinMain` | SDL generates its own: `-DSDL_MAIN_HANDLED` |
| `expf` and friends twice | In `libgcc` and in the CRT: `/force:multiple` |
| zlib twice | `nod.lib` is a Rust library that already carries it: drop `z.lib` |
| 13 unresolved MinGW symbols | What GCC's objects ask of MinGW's CRT and the "store" one does not have: `__mingw_vfprintf` and friends, `sincos`, `gettimeofday`, winpthreads' mutexes and `pthread_once`. They are in `src/uwp/compat_mingw.c`, along with a stand-in for `GetUserProfileDirectoryW`, which does not exist in UWP |
| The executable imported `WINHTTP.dll` | From the updater. In an App Container that DLL will not load: the updater is replaced by an empty one |
| Seven clang errors | Five of the Aurora changes below, plus Windows' `ftsystem.c` (it uses `CreateFileA`: the generic one is used instead) and freetype's configuration, which `src/uwp/include/freetype/config/ftoption.h` sets: no bzip2, and the zlib that is already there |

## The eight Aurora changes

They ship as an applicable patch, because Aurora is MIT:

| File | Why |
|---|---|
| `lib/dolphin/dvd/dvd.cpp` | `CreateFileA` and `CreateFileMappingA` do not exist in UWP: `CreateFile2`, `CreateFileMappingFromApp` and `MapViewOfFileFromApp` |
| `lib/system_info.cpp` | No WMI in UWP: the CPU model comes from `__cpuid` |
| `lib/dawn/BackendBinding.cpp` | Dawn's surface comes from the `CoreWindow`, through the reference `libuwp.dll` provides |
| `lib/webgpu/gpu.cpp` | UWP's Dawn is older: no `DawnNative.h`, only the instance toggles, and caching through `loadDataFunction`/`storeDataFunction` |
| `lib/input.cpp` | `SDL_Init` with `SDL_INIT_HAPTIC` **fails** on that SDL and the game died with FATAL: only joystick and gamepad are started |
| `lib/io.cpp` | UWP SDL3's `SDL_CreateDirectory` **does not create intermediate folders**, and the memory card lives in `<user>\USA\Card A`. Result: "There is no Memory Card in Slot A". In UWP, `std::filesystem::create_directories` |
| `lib/webgpu/gpu_cache.cpp` | The compiled shaders are saved under a key that does not depend on the console, and they can travel in the package: [below](#the-shaders-and-what-can-be-saved-of-them) |
| `lib/gfx/pipeline_cache.cpp` | Five threads prepare them, and the log says when they are done |

## `melee-pc`, untouched

That project publishes no license, so its code is not here ([`NOTICE.md`](../NOTICE.md)), and **the recipe does not
change any of its files**. Two of them do not build for UWP as they are, and both are solved from outside:

- **`src/pc/file_cache.cpp`** includes `unistd.h`, which the MSVC ABI does not have. `src/uwp/include/unistd.h` is one of
  ours, with the only two things that file misses: `S_ISDIR` and `S_ISREG`. Only clang sees that folder; GCC has its own,
  and needs it.
- **`src/pc/updater.cpp`** downloads with `WINHTTP.dll` and opens the browser with `ShellExecuteA`, and a packaged app has
  neither: with that DLL among its imports, the executable does not load on the console. It is not compiled.
  `src/uwp/updater_uwp.cpp` takes its place, an API that does nothing.

## The shaders, and what can be saved of them

The game knows in advance 6,021 shader configurations, and prepares them in the background while you are in the menus.
Each one goes through three steps:

| Step | What it does | Can it be saved? |
|---|---|---|
| 1. Translate | Dawn turns Aurora's code (WGSL) into HLSL | Yes, together with step 2, in `dawn_cache.db` |
| 2. Compile | FXC, the Windows compiler, turns that into DXBC | Yes |
| 3. Create | The console's driver makes the pipeline out of the DXBC | **Not on an Xbox** |

The first two are the expensive ones: on a Series X with seven threads, 230 seconds with nothing saved and 71 with
everything saved.

**Why what was saved was not used.** Dawn puts a digest of the graphics card in every key, and on an Xbox that digest
carries the version of the system. Every update of the console made the whole cache useless, and two consoles did not
share a single entry. `gpu_cache.cpp` skips that digest and keeps everything else: the version of Dawn and the whole
request, with the code, the options and the limits, which is what decides the result.

**They can travel in the package.** Since the key is the same on every console, a cache taken from one works on another.
If the package carries `initial_dawn_cache.db`, the game reads it first, without ever writing to it.
`tools/semilla_dawn.py` makes it out of the one on your console ([`INSTALL.md`](INSTALL.md) section 8). It is not here
because it is compiled out of other people's code.

**Five threads, measured** on a Series X in the middle of a four-CPU match:

| Threads | Ready after | Frames over 33 ms meanwhile, in each run |
|---|---|---|
| 4 | 85.5 and 83.4 s | 0 and 0 |
| **5** | **73.6 and 73.8 s** | **0 and 1** |
| 6 | 70.8 s | 1 |
| 7 | 72.8, 72.1 and 72.4 s | 9, 4 and 6 |

**How it ended up**, with the package just installed and the shaders inside it: ready after 73.0 seconds on a Series S, and
77.9 and 76.7 during two four-CPU matches; the version before took 252. On a Series X, 71.5.

**It does not go any lower.** Saving the finished pipeline would leave it in seconds, but on an Xbox `GetCachedBlob` and
`CreatePipelineLibrary` bring the graphics driver down (`DXGI_ERROR_DRIVER_INTERNAL_ERROR`). It was tried with a minimal
app that does nothing else. That is why step 3 is repeated on every start.

## The port's own UWP layer

- **`src/uwp/entrada_uwp.cpp`** is the entry point, and it does six things: finds `LocalState`,
  redirects output to a file there (there is no console in UWP), reads an environment file and pushes
  it into the CRT with `_putenv_s` — in UWP `getenv` does not see the system environment, but it does
  see the CRT's — **joins the split disc**, finds the disc, and enters the game through
  `SDL_RunApp`. And it asks SDL for two things:
  - `SDL_HINT_WINRT_HANDLE_BACK_BUTTON`, because on an Xbox **B** is also "back" and, if nobody
    handles it, it closes the app;
  - `SDL_HINT_JOYSTICK_WGI`, without which **there is no controller**: UWP SDL3 ships
    Windows.Gaming.Input switched off, and that is the only route controllers take on a console. The
    user tried the port and no button responded except the system's; the log had no `Added
    controller` line at all. With the hint, `Added controller 'Xbox One Game Controller'` shows up.
- **`src/uwp/compat_mingw.c`**: the 13 symbols above.
- **`src/uwp/updater_uwp.cpp`**: the empty updater.
- **`src/uwp/include/`**: the two headers only clang sees, `unistd.h` and freetype's `ftoption.h`.

## Seven packages in one evening

This is how each thing showed up, and in this order:

| | What happened |
|---|---|
| 1 | It boots: D3D12 on the console's GPU, 1920×1080, and it seeds 11 905 pipelines from its cache. Then dies with `FATAL … SDL not built with haptic support` |
| 2 | No longer dies. The disc is missing, and the portal answers **500** to 1.06 GiB |
| 3 | In two 900 MiB parts, **500 again**; in five 250 MiB ones, fine. Now: "There is no Memory Card in Slot A", and the input thread fails with `_beginthreadex not supported` |
| 4 | Card created and the 1 000 Hz thread running. The `_beginthreadex` was SDL3's headers compiled with MinGW passing it, and UWP SDL3 rejecting it: the C is compiled with `-DSDL_BeginThreadFunction=NULL` |
| 5 | "Create Game Data? Yes / No", with **B** now handled |
| 6 | **The controller did not respond.** The Windows.Gaming.Input hint |
| 7 | The tiles |

And afterwards: the user created the save and played. With no controller, a four-minute four-CPU
match averaged **59.86 FPS**, and the only slow frames coincide with the screenshots being taken.

## What is missing

- **Developer Mode suspension**: coming back from Home, the game starts over.
- The warning `aurora::card: Failed to close file at idx: 0` shows up twice before the save is
  created. It does the same on the PC and is harmless.
