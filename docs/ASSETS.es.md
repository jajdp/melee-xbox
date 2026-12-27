# Los mosaicos del paquete — cinco imágenes, y pueden ser tuyas

*(English: [ASSETS.md](ASSETS.md))*

Este repositorio **no lleva arte**. Los mosaicos de las consolas donde se probó se hicieron con el arte del propio juego,
que es de Nintendo, así que no están aquí ([`../NOTICE.es.md`](../NOTICE.es.md)).

Para que el juego funcione no hace falta ninguno: el que falte lo hace el empaquetador de **color liso**. Para usar los
tuyos, guárdalos en `package\Assets\` con estos nombres y medidas, y vuelve a empaquetar con una versión mayor:

| Archivo | Medida | Qué hace la consola con él |
|---|---|---|
| `Square150x150Logo.png` | 150 × 150 | **El mosaico que se ve de verdad** en Mis juegos y aplicaciones |
| `SplashScreen.png` | 620 × 300 | **La pantalla de carga**, la otra imagen que se ve de verdad |
| `Square44x44Logo.png` | 44 × 44 | Icono pequeño, en listas |
| `StoreLogo.png` | 50 × 50 | El logo del paquete |
| `Wide310x150Logo.png` | 310 × 150 | El mosaico ancho: lo pide el manifiesto y la consola no lo dibuja |

- **Las medidas exactas, y en PNG.** El empaquetador se detiene si alguno no cumple.
- El fondo del manifiesto es transparente, así que por donde tu imagen lo sea se ve el panel de la consola.
- Que el arte sea tuyo: las capturas, los logotipos y los dibujos del juego son de sus dueños, y un paquete que los lleve es
  un paquete que no puedes compartir.
