# Patrician III Localization – Telepítés (Magyar)

Ez az útmutató a Patrician III (GOG vagy Steam) magyar fordításának telepítését írja le.

1. Telepítse a Patrician III-at a GOG-ról vagy a Steamről.
2. Töltse le a [P3Modding modloadert](https://p3modding.github.io/modloader.html), és másolja a `p3_modloader.dll` és a `Patrician3_modloader.exe` fájlt a játék mappájába (ahol a játék `.exe` fájlja van).
3. A [kiadások oldaláról](../../../../releases) töltse le a `patrician3-localization-<version>.zip` fájlt, és csomagolja ki a játék mappájába. A `mods` mappában ekkor ott lesz a `patrician3_localization.dll` és a `localization.ini`.
4. Nyissa meg a `mods\localization.ini` fájlt a Jegyzettömbben, és állítsa be: `language=hu`. Az alapértelmezés az angol (`en`): e beállítás vagy e fájl nélkül a játék változatlan marad. Frissítéskor a zip felülírja a fájlt, ezért a nyelvet állítsa be újra.
5. Ennyi az egész: a küldetések, a hadjáratok listája, a tanulóút és a stáblista is le van fordítva, és a zip minden nyelvhez tartalmazza a főmenü képeit (`mods\localization\<code>\`).
6. A játékot a `Patrician3_modloader.exe` fájllal indítsa.

Nem kötelező: a [P3Modding `mods.zip`](https://github.com/P3Modding/p3-lib/releases/tag/0.1.15) további modjai ugyanabba a `mods` mappába kerülnek.

**Frissítés a régi német modról:** először törölje a `mods\german_localization.dll` fájlt. A mod két példánya zavarja egymást.

## Gond van?

- **A játék még mindig angol:** A `localization.ini` a `mods` mappában van, és a `Patrician3_modloader.exe` fájllal indítja a játékot?
- **Induláskor hibaüzenet sorolja fel a nyelveket:** Hibás a nyelv kódja a `localization.ini` fájlban.
- **A játék már magyar, mert kicserélték a fájljait (például a `Patrician3.exe` fájlt):** A mod csak az eredeti angol változattal működik. Állítsa helyre a játék fájljait a GOG-ban vagy a Steamben.
- **Más nyelvű a főmenü, vagy csonka a kiemelés:** A korábbi változatok német csomagjának különálló fájljai elsőbbséget élveznek a moddal szemben. Törölje a játék mappájából az `images\Options\Hauptmenu.jpg`, `p_hmenu01.bmp`, `hmenu_colormap.bmp` és `scripts\textures.ini` fájlt (valamint a `maps\Standard24.gmf` fájlt, a `missions` és a `missions_addon` mappát, ha egy régebbi csomag hozta létre őket), vagy telepítse újra a játékot.

A fordítást anyanyelvi beszélő még nem nézte át. A javításokat szívesen fogadjuk.

Vissza az [áttekintéshez](../../README.md)
