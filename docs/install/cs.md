# Patrician III Localization – Instalace (Čeština)

Tento návod popisuje instalaci českého překladu hry Patrician III (GOG nebo Steam).

1. Nainstalujte Patrician III z GOG nebo ze Steamu.
2. Stáhněte [modloader P3Modding](https://p3modding.github.io/modloader.html) a zkopírujte soubory `p3_modloader.dll` a `Patrician3_modloader.exe` do složky hry (tam, kde je soubor `.exe` hry).
3. Ze [stránky vydání](../../../../releases) stáhněte `patrician3-localization-<version>.zip` a rozbalte jej do složky hry. Ve složce `mods` pak budou soubory `patrician3_localization.dll` a `localization.ini`.
4. Otevřete `mods\localization.ini` v Poznámkovém bloku a nastavte `language=cs`. Výchozí je angličtina (`en`): bez tohoto nastavení nebo bez tohoto souboru zůstane hra beze změny. Při aktualizaci zip soubor přepíše, proto jazyk nastavte znovu.
5. To je vše: mise, seznam tažení, výuka i závěrečné titulky jsou přeložené a zip obsahuje také obrázky hlavní nabídky pro každý jazyk (`mods\localization\<code>\`).
6. Hru spouštějte souborem `Patrician3_modloader.exe`.

Volitelně: další mody z [`mods.zip` P3Modding](https://github.com/P3Modding/p3-lib/releases/tag/0.1.15) patří do téže složky `mods`.

**Aktualizace ze starého německého modu:** nejprve smažte `mods\german_localization.dll`. Dvě kopie modu si navzájem překážejí.

## Potíže?

- **Hra je stále anglicky:** Je `localization.ini` ve složce `mods` a spouštíte hru souborem `Patrician3_modloader.exe`?
- **Chybové hlášení při startu vypisuje jazyky:** Kód jazyka v `localization.ini` je chybný.
- **Hra už je česky, protože v ní byly vyměněny soubory (například `Patrician3.exe`):** Mod funguje jen s původní anglickou verzí. Obnovte soubory hry v GOG nebo ve Steamu.
- **Hlavní nabídka v jiném jazyce nebo uříznuté zvýraznění:** Volné soubory z německého archivu dřívějších verzí mají před modem přednost. Ve složce hry smažte `images\Options\Hauptmenu.jpg`, `p_hmenu01.bmp`, `hmenu_colormap.bmp`, `scripts\textures.ini` (a také `maps\Standard24.gmf`, `missions` a `missions_addon`, pokud je přidal starší archiv) nebo hru nainstalujte znovu.

Překlad zatím nezkontroloval rodilý mluvčí. Opravy jsou vítány.

Zpět na [přehled](../../README.md)
