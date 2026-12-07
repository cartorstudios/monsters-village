# Monsters Village — Cartor Studios

Juego web (merge + aldea) empaquetado como app Android con Capacitor.

## Cómo genera el APK + AAB de prueba

Cada vez que hacés **push a `main`** (o lo corrés a mano desde la pestaña **Actions → Build Android → Run workflow**), GitHub Actions:

1. Instala Node, Java y el Android SDK.
2. Genera la carpeta `android/` con Capacitor (`npx cap add android`).
3. Compila **APK** (`app-debug.apk`) y **AAB** (`app-debug.aab`) de prueba.
4. Sube un **Release** con un `.zip` que contiene el APK y el AAB:
   `monsters-village-v1.0.N.zip`

Los encontrás en la pestaña **Releases** del repo.

### Links directos (siempre la última versión)
- ZIP (APK + AAB): https://github.com/towersdeveloper/monsters-village/releases/latest/download/monsters-village-latest.zip
- Solo el APK: https://github.com/towersdeveloper/monsters-village/releases/latest/download/monsters-village-latest.apk

### Desde Actions
En **Actions**, entrá a la corrida y bajá el archivo de la sección **Artifacts**, al final de la página (necesitás estar logueado en GitHub).

## Para instalar en el celu
- Bajá el `.apk` del Release y abrilo en el teléfono (permití "instalar apps desconocidas").
- El `.aab` es para subir a Google Play (esta es versión de prueba sin firmar; para publicar hay que firmarla).

## Estructura
- `www/index.html` — el juego.
- `www/img/` — sprites 3D, texturas y fondo del menú.
- `www/music/` — música (3 temas de aldea + tema de batalla).
- `android-res/` — ícono de la app en todos los tamaños (el workflow lo copia al proyecto Android).
- `android-src/MainActivity.java` — pantalla completa de juego (sin franjas en horizontal); el workflow lo copia.
- `store/` — ícono para Google Play (512×512) y original 1024×1024.
- `capacitor.config.json` — nombre y package (`com.cartorstudios.monstersvillage`).
- `.github/workflows/build.yml` — compila y publica el Release.

## Actualizar el juego
Reemplazá `www/index.html` (y `www/img/`, `www/music/` si cambiaron) y hacé push a `main`.
El botón Atrás de Android usa el plugin `@capacitor/app` (ya está en `package.json`).
El número de versión sale solo del número de corrida (`1.0.N`).

## Política de privacidad
- Versión web (cuando GitHub Pages esté activado): https://towersdeveloper.github.io/monsters-village/
- Siempre disponible: https://github.com/towersdeveloper/monsters-village/blob/gh-pages/PRIVACIDAD.md
- Fuente: rama `gh-pages`.
