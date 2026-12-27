# Patrician III Localization – Instalacja (Polski)

Ta instrukcja opisuje instalację polskiego tłumaczenia gry Patrician III (GOG lub Steam).

1. Zainstaluj Patrician III z GOG lub Steam.
2. Pobierz [modloader P3Modding](https://p3modding.github.io/modloader.html) i skopiuj pliki `p3_modloader.dll` oraz `Patrician3_modloader.exe` do folderu gry (tam, gdzie znajduje się plik `.exe` gry).
3. Pobierz `patrician3-localization-<version>.zip` ze [strony wydań](../../../../releases) i rozpakuj go w folderze gry. W folderze `mods` znajdą się wtedy pliki `patrician3_localization.dll` i `localization.ini`.
4. Otwórz `mods\localization.ini` w Notatniku i ustaw `language=pl`. Domyślny jest angielski (`en`): bez tego ustawienia lub bez tego pliku gra pozostaje bez zmian. Przy aktualizacji plik zip nadpisuje ten plik, dlatego ustaw język ponownie.
5. To wszystko: misje, lista kampanii, samouczek i napisy końcowe są przetłumaczone, a plik zip zawiera też obrazy menu głównego dla każdego języka (`mods\localization\<code>\`).
6. Uruchom grę plikiem `Patrician3_modloader.exe`.

Opcjonalnie: inne mody z [`mods.zip` P3Modding](https://github.com/P3Modding/p3-lib/releases/tag/0.1.15) umieszcza się w tym samym folderze `mods`.

**Aktualizacja ze starego niemieckiego moda:** najpierw usuń `mods\german_localization.dll`. Dwie kopie moda przeszkadzają sobie nawzajem.

## Problemy?

- **Gra jest nadal po angielsku:** czy `localization.ini` leży w folderze `mods` i czy uruchamiasz grę plikiem `Patrician3_modloader.exe`?
- **Komunikat o błędzie przy starcie wymienia języki:** kod języka w `localization.ini` jest błędny.
- **Gra jest już po polsku, bo podmieniono w niej pliki (na przykład `Patrician3.exe`):** mod działa tylko z oryginalną angielską wersją. Przywróć pliki gry w GOG lub Steam.
- **Menu główne w innym języku lub ucięte podświetlenie:** luźne pliki z niemieckiego archiwum zasobów wcześniejszych wersji mają pierwszeństwo przed modem. Usuń w folderze gry `images\Options\Hauptmenu.jpg`, `p_hmenu01.bmp`, `hmenu_colormap.bmp`, `scripts\textures.ini` (oraz `maps\Standard24.gmf`, `missions` i `missions_addon`, jeśli dodało je starsze archiwum) lub zainstaluj pliki gry ponownie.

Tłumaczenia nie sprawdził jeszcze native speaker. Poprawki są mile widziane.

Powrót do [przeglądu](../../README.md)
