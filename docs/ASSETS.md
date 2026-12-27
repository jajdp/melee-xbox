# Package tiles — five images, and they can be yours

*(Español: [ASSETS.es.md](ASSETS.es.md))*

This repository ships **no artwork**. The tiles on the consoles this was tested on were made from the game's own art,
which belongs to Nintendo, so they are not here ([`../NOTICE.md`](../NOTICE.md)).

You do not need any to get the game running: whichever is missing, the packer makes in a **plain colour**. To use your
own, save them in `package\Assets\` with these names and sizes, and package again with a higher version:

| File | Size | What the console does with it |
|---|---|---|
| `Square150x150Logo.png` | 150 × 150 | **The tile you actually see** in My games & apps |
| `SplashScreen.png` | 620 × 300 | **The loading screen**, the other image you really see |
| `Square44x44Logo.png` | 44 × 44 | Small icon, in lists |
| `StoreLogo.png` | 50 × 50 | The package's logo |
| `Wide310x150Logo.png` | 310 × 150 | The wide tile: the manifest asks for it, the console does not draw it |

- **Exact sizes, and PNG.** The packer stops if one is not.
- The manifest's background is transparent, so the dashboard shows through wherever your image is transparent.
- Keep the art yours: screenshots, logos and drawings from the game belong to their owners, and a package that carries
  them is a package you cannot share.
