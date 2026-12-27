# Changelog

All notable changes to this repository. Dates are `YYYY-MM-DD`.

The versions here are **the repository's**, not the package's. The package version is whatever you
pass to the packer, and it has to go up on every package you install.

## [1.1.0] — 2026-12-26

### Added

- **The shaders are ready in a little over a minute, and stay that way.** On a Series S it took 252 seconds, and it took them
  again whenever the console updated itself: the cache was saved under a key that carries the version of the system. Now
  the key does not depend on the console, and five threads do the work instead of four. 73 seconds on a Series S and 71.5 on
  a Series X. The very first start still takes minutes, unless the shaders travel in the package.
- **`tools/semilla_dawn.py`** makes the file that puts them in the package, out of the cache of your own console.
  `docs/INSTALL.md` section 8 explains it.
- The game's log says when the shaders are ready: `Known pipelines ready 73.0 s after start`.
- The packer makes in a plain colour whichever tile is missing, takes the publisher from your certificate, and leaves
  `Microsoft.VCLibs` next to the package.

### Changed

- **`docs/INSTALL.md` is written again, and it can be followed to the end.** It has the command that downloads each thing,
  with its version, how to know it is there, and what each error means. It was followed from an empty folder: the README
  says what came out.
- **The PC version no longer has to be compiled first.** Configuring it with CMake is enough, and that takes a minute.
- **No file of `melee-pc` is changed any more.** Two had to be edited by hand. Now a header of ours and a stand-in take care
  of it.
- The parts of the disc are always called `melee.rvz.parte1` and so on, whatever your disc is called.

### Fixed

- **`construir-uwp.bat` could not work outside the author's machine.** It looked for its own sources in the working
  folder, where nothing had put them, and had the version of clang and a folder of GCC written in. It finds all that by
  itself now, checks every folder before starting, and says which one is wrong.
- The commands in the README called the packer with options it did not have.
- The credits left out `melee-pc`, which is what runs here, and SternXD, who updated the SDL3 this uses.

### Removed

- `tools/gpu_uwp.py` and `tools/system_info_uwp.py`: they repeated two of the changes the patch already makes.

## [1.0.4] — 2026-12-26

### Changed

- **It has now been played on an Xbox Series S, and it runs well.** The README used to say that console
  had never been tried, because it had not. It is the same package as on the Series X, with nothing
  changed for it. Over a session of four and a half minutes, the game's own log gives 59.8 FPS on
  average, leaving out the start-up. The recipe and the tools are the same as in 1.0.3.

## [1.0.3] — 2026-11-03

### Changed

- **This repository no longer explains itself by pointing at other repositories of this
  catalogue.** Comments and documentation introduced a decision, a trap or a default as "the same
  as in such-and-such other port of ours" — which asked anyone who came here for this game to go
  and read about a different one first. Each of those comparisons carried a fact that reads better
  stated outright, so that is what is written now.

  What is still cited is everything that is **not** ours: the upstream project, the third-party
  forks the recipe is built on, and the files taken from them under their own license.

- What stays cited is Dusklight, which is TwilitRealm's and SternXD's, and is where the
  `SDL_HINT_JOYSTICK_WGI` trick comes from.

## [1.0.2] — 2026-10-20

### Changed

- **The comments no longer name the author's own console.** Several of them said measurements were
  taken on a console called by its private name, which means nothing to anyone else and should never
  have left the private project. They now say "an Xbox Series X", which is the fact that matters. Only
  comments changed; every number and every date is the same.
- **The README now says which console this was tested on, and which one it was not.** Everything here
  was built and measured on an **Xbox Series X** in Developer Mode; a **Series S has never been tried**,
  so nothing here says anything about one. The wording used to say "Xbox Series", which reads as if it
  covered both, and it does not.

## [1.0.1] — 2026-10-13

### Fixed

- **The two path-substitution tables no longer carry this machine's paths as keys.**
  `SUSTITUIR_INC` and `SUSTITUIR_FUENTE` are compared against what *your* tree's
  `compile_commands.json` says, so with hardcoded keys they would never have matched on another
  machine — and the substitutions they exist for (UWP's headers, and freetype's generic
  `ftsystem.c` instead of the Windows one that opens with `CreateFileA`) would have been skipped
  **silently**, with the build failing later and elsewhere. They are now derived from `MELEE_SRC`.
- The packer's docstring no longer quotes a certificate thumbprint.

## [1.0.0] — 2026-10-13

First publication. The recipe for the UWP port, as it was applied to the build that is played with a
controller on a real Xbox Series X at 59.86 FPS.

### Added

- **`tools/construir_uwp.py`** — the translator, and the reason this port exists at all: it walks
  the desktop build's `compile_commands.json` and sends each command to **GCC or clang** depending
  on what it is. The game's C needs GCC, because `scalar_storage_order("big-endian")` is a GCC-only
  extension; everything else goes to clang with the MSVC ABI. Then one `.lib` per target and a link
  with `ld.lld` at a fixed base, no ASLR, no high entropy.
- **`patches/aurora-uwp.patch`** — the six Aurora files the port changes: `CreateFile2` instead of
  the desktop-only calls, the CPU model without WMI, Dawn's surface from the `CoreWindow`, the older
  UWP Dawn's API, `SDL_Init` without haptics, and `create_directories` for the memory card's path.
- **`tools/gpu_uwp.py`** and **`tools/system_info_uwp.py`** — two of those changes as guarded
  scripts, for trees where the patch does not apply cleanly.
- **`src/uwp/`** — the WinRT entry point (which joins the split disc, redirects output to a file in
  `LocalState`, loads an environment file, asks SDL to handle **B**, and sets the
  Windows.Gaming.Input hint without which no controller is ever seen), a shim for the MinGW CRT
  symbols the "store" CRT lacks, and an empty updater so the executable does not import
  `WINHTTP.dll`.
- **`tools/empaquetar_uwp.py`**, **`tools/partir_disco.py`**, **`tools/censo_compdb.py`** — the
  packer, the splitter (the portal answers 500 to 1.06 GiB, and to 900 MiB parts, but takes 250 MiB
  ones) and a small census of what the compile database contains.
- **Documentation in both languages**, with the seven packages of that first evening and what each
  one fixed.

### Not included, on purpose

- The disc, the game data, the executable, the `.msix`, the saves and the package tiles.
- **`melee-pc`'s two files.** That project has no license, so its blocks were split out of the
  patch and are described instead.
- The UWP libraries (Dawn, SDL3, `libuwp`): other people's binaries.
