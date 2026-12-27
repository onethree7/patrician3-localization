//! Game fonts with the characters the original ones lack.
//!
//! A game font is a picture with one row of equally wide cells. `scripts/fonts.ini`
//! names the picture and its cell size, and the character list of the executable names
//! the character of each cell. The pictures in `data/fonts/` (made by
//! `tools/gfx/fonts.py`) keep the original cells and add those of [`NEW_CHARACTERS`],
//! for all character sets together. The game gets the cells its language has a byte for.
//!
//! AIM.dll picks its decoder by the file extension, so `fonts.ini` has to ask for
//! `.tga` where the archive holds `.aim`; the archiver hooks open the original file
//! for that name and serve the extended picture.

use crate::charset::Charset;
use std::ffi::CString;

/// Characters of the original list at [`LIST_RVA`], after the printable ASCII ones.
const ORIGINAL_EXTENDED: &str = "°äöüÄÖÜßáéíóúàèìòùâêîôû";
const ORIGINAL_CELLS: usize = 118;
/// Characters of the added cells, in the order of `NEW` in `tools/gfx/fonts.py`.
///
/// `« » º ª ð` stay without a glyph on purpose, and `ý` in Windows-1252: two original
/// missions carry uninitialized memory behind a text ("ýýýý\u{ad}º««««"), which would
/// become visible. Only the German table keeps it. The languages of Windows-1250 need
/// three of these bytes (`ý đ ş`); a test makes sure that their tables drop that memory.
const NEW_CHARACTERS: &str = "åÅæÆøØñÑçÇãÃõÕëËïÏœŒÁÀÂÉÈÊÍÌÎÓÒÔÚÙÛ¡¿–—„“”‚‘’…ĄĆĘŁŃŚŹŻąćęłńśźż\
ČĎĚŇŘŠŤŮÝŽčďěňřšťůýžĹĽŔĺľŕŐŰőűĐđĂŞŢăşţ";

/// The only pointer to a character list that the font loader (0xC1230) reads.
pub(crate) const LIST_SLOT_RVA: usize = 0x2bf340;
pub(crate) const LIST_RVA: usize = 0x2bf2c8;

struct Atlas {
    /// Path in `scripts/fonts.ini`, without the extension.
    path: &'static str,
    /// Cell width and height, the first two numbers of `Params`.
    cell: (usize, usize),
    /// Run-length encoded TGA. AIM.dll only reads plain ones.
    picture: &'static [u8],
}

macro_rules! atlas {
    ($name:literal, $width:literal, $height:literal) => {
        Atlas {
            path: concat!("fonts/", $name),
            cell: ($width, $height),
            picture: include_bytes!(concat!("../../data/fonts/", $name, ".tga")),
        }
    };
}

const ATLASES: [Atlas; 6] = [
    atlas!("tiepolo_black16", 15, 16),
    atlas!("tiepolo_bold16", 15, 16),
    atlas!("tiepolo_black20", 19, 20),
    atlas!("elgreco24", 26, 24),
    atlas!("tiepolo_bold24", 25, 24),
    atlas!("elgreco72", 80, 75),
];

/// The game's character list, as the bytes at [`LIST_RVA`].
pub(crate) fn original_list() -> Result<CString, String> {
    let bytes = cells(Charset::Western).take(ORIGINAL_CELLS);
    CString::new(bytes.map(|(_, byte)| byte).collect::<Vec<_>>()).map_err(|error| error.to_string())
}

/// The character list of the extended pictures.
pub(crate) fn extended_list(charset: Charset) -> Result<CString, String> {
    CString::new(cells(charset).map(|(_, byte)| byte).collect::<Vec<_>>())
        .map_err(|error| error.to_string())
}

/// Cells of the pictures in `data/fonts/` that `charset` uses, with their byte.
fn cells(charset: Charset) -> impl Iterator<Item = (usize, u8)> {
    all_characters()
        .enumerate()
        .filter_map(move |(cell, character)| Some((cell, drawn_byte(charset, character)?)))
}

/// Byte of `character`, unless it has to stay invisible (see [`NEW_CHARACTERS`]).
fn drawn_byte(charset: Charset, character: char) -> Option<u8> {
    let hidden = charset == Charset::Western && character == 'ý';
    charset.byte(character).filter(|_| !hidden)
}

fn all_characters() -> impl Iterator<Item = char> {
    (' '..='~')
        .chain(ORIGINAL_EXTENDED.chars())
        .chain(NEW_CHARACTERS.chars())
}

/// Whether the extended fonts have a glyph for `character` (`\n` and the like count).
/// The degree sign is listed, but its cell is empty in some original atlases.
#[cfg(test)]
pub(crate) fn has_glyph(charset: Charset, character: char) -> bool {
    character.is_ascii()
        || (character != '°'
            && drawn_byte(charset, character).is_some()
            && all_characters().any(|listed| listed == character))
}

/// Archive name of an extended picture: `fonts/x.tga` is made from `fonts/x.aim`.
pub(super) fn archive_name(name: &[u8]) -> Option<Vec<u8>> {
    find(&super::normalize(name))?;
    let mut original = name[..name.len() - 4].to_vec();
    original.extend_from_slice(b".aim");
    Some(original)
}

/// The atlas of a normalized `.tga` path.
fn find(path: &str) -> Option<&'static Atlas> {
    let stem = path.strip_suffix(".tga")?;
    ATLASES.iter().find(|atlas| atlas.path == stem)
}

/// The extended picture behind a normalized `.tga` path.
pub(super) fn picture(path: &str, charset: Charset) -> Option<Vec<u8>> {
    let atlas = find(path)?;
    pick(&expand(atlas.picture)?, atlas.cell.0, charset)
}

/// A plain TGA with only the cells of `charset`, in the order of [`extended_list`].
fn pick(picture: &[u8], width: usize, charset: Charset) -> Option<Vec<u8>> {
    let used: Vec<usize> = cells(charset).map(|(cell, _)| cell).collect();
    let (header, pixels) = picture.split_at_checked(HEADER)?;
    let row = u16::from_le_bytes([header[12], header[13]]) as usize * 4;
    let mut out = header.to_vec();
    out[12..14].copy_from_slice(&u16::try_from(used.len() * width).ok()?.to_le_bytes());
    for line in pixels.chunks_exact(row) {
        for cell in &used {
            out.extend_from_slice(line.get(cell * width * 4..(cell + 1) * width * 4)?);
        }
    }
    Some(out)
}

const HEADER: usize = 18;

/// Turns a run-length encoded 32-bit TGA without a colour map into a plain one.
fn expand(data: &[u8]) -> Option<Vec<u8>> {
    const ENCODED: u8 = 10;
    const PLAIN: u8 = 2;
    let header = data.get(..HEADER)?;
    if header[0] != 0 || header[1] != 0 || header[2] != ENCODED || header[16] != 32 {
        return None;
    }
    let size = |at: usize| u16::from_le_bytes([header[at], header[at + 1]]) as usize;
    let length = HEADER + size(12) * size(14) * 4;
    let mut out = Vec::with_capacity(length);
    out.extend_from_slice(header);
    out[2] = PLAIN;
    let mut at = HEADER;
    while out.len() < length {
        let packet = *data.get(at)?;
        let count = (packet & 0x7f) as usize + 1;
        at += 1;
        if packet & 0x80 != 0 {
            let pixel = data.get(at..at + 4)?;
            out.extend(pixel.iter().copied().cycle().take(4 * count));
            at += 4;
        } else {
            out.extend_from_slice(data.get(at..at + 4 * count)?);
            at += 4 * count;
        }
    }
    (out.len() == length).then_some(out)
}

/// `fonts.ini` with `.tga` for `.aim` in every section that describes an original
/// atlas; a font of another mod, or one with another cell size, stays. `None` if
/// nothing changed.
pub(super) fn translate_ini(data: &[u8]) -> Option<Vec<u8>> {
    let text: String = data.iter().map(|byte| *byte as char).collect();
    let mut out = String::with_capacity(text.len());
    let mut changed = false;
    for section in split_sections(&text) {
        let value = |wanted: &str| {
            section.lines().find_map(|line| {
                let (key, value) = line.split_once('=')?;
                key.trim()
                    .eq_ignore_ascii_case(wanted)
                    .then_some(value.trim())
            })
        };
        let replacement = value("Font").and_then(|font| {
            let path = super::normalize(font.as_bytes());
            let atlas = ATLASES
                .iter()
                .find(|atlas| path.strip_suffix(".aim") == Some(atlas.path))?;
            let mut params = value("Params")?.split_whitespace().map(str::parse);
            let cell = (params.next()?.ok()?, params.next()?.ok()?);
            (cell == atlas.cell).then(|| (font, format!("{}.tga", &font[..font.len() - 4])))
        });
        match replacement {
            Some((font, extended)) => {
                out.push_str(&section.replace(font, &extended));
                changed = true;
            }
            None => out.push_str(section),
        }
    }
    changed.then(|| out.chars().map(|c| c as u8).collect())
}

/// Splits before every line that starts with `[`.
fn split_sections(text: &str) -> Vec<&str> {
    let mut sections = Vec::new();
    let mut start = 0;
    for (at, _) in text.match_indices("\n[") {
        sections.push(&text[start..=at]);
        start = at + 1;
    }
    sections.push(&text[start..]);
    sections
}

#[cfg(test)]
mod tests {
    use super::*;

    const CHARSETS: [Charset; 2] = [Charset::Western, Charset::Central];

    #[test]
    fn every_picture_has_a_cell_for_every_character() {
        assert_eq!(original_list().unwrap().as_bytes().len(), ORIGINAL_CELLS);
        for charset in CHARSETS {
            let count = extended_list(charset).unwrap().as_bytes().len();
            // The renderers keep the cell of a character in one byte.
            assert!(count <= 256);
            for atlas in &ATLASES {
                let path = format!("{}.tga", atlas.path);
                let picture = picture(&path, charset).unwrap();
                let size = |at: usize| u16::from_le_bytes([picture[at], picture[at + 1]]) as usize;
                let (width, height) = atlas.cell;
                assert_eq!((size(12), size(14)), (width * count, height), "{path}");
                assert_eq!(picture.len(), HEADER + width * count * height * 4, "{path}");
                // Direct3D 11 textures are at most 16384 pixels wide.
                assert!(size(12) <= 16384);
                for (cell, character) in all_characters()
                    .filter(|character| drawn_byte(charset, *character).is_some())
                    .enumerate()
                {
                    // The original atlases have empty cells (space, some a degree sign).
                    let visible = (0..height).any(|y| {
                        let start = HEADER + (y * count + cell) * width * 4;
                        picture[start..start + width * 4]
                            .chunks(4)
                            .any(|pixel| pixel[3] > 100)
                    });
                    assert!(visible || " °".contains(character), "{path}: {character:?}");
                }
            }
        }
    }

    /// The game advances by the ink of a cell and draws the empty columns before it as a gap.
    #[test]
    fn letters_start_at_the_left_edge_of_their_cell() {
        for atlas in &ATLASES {
            let picture = picture(&format!("{}.tga", atlas.path), Charset::Western).unwrap();
            let count = extended_list(Charset::Western).unwrap().as_bytes().len();
            let (width, height) = atlas.cell;
            for letter in ('A'..='Z').chain('a'..='z') {
                let cell = letter as usize - ' ' as usize;
                let inked = |x: usize| {
                    (0..height)
                        .any(|y| picture[HEADER + ((y * count + cell) * width + x) * 4 + 3] > 40)
                };
                assert!(inked(0) || inked(1), "{}: {letter}", atlas.path);
            }
        }
    }

    #[test]
    fn characters_are_listed_once() {
        for charset in CHARSETS {
            let list = extended_list(charset).unwrap();
            let mut bytes = list.as_bytes().to_vec();
            bytes.sort_unstable();
            bytes.dedup();
            assert_eq!(bytes.len(), list.as_bytes().len());
        }
        let western = extended_list(Charset::Western).unwrap();
        for hidden in [0xfd, 0xf0, 0xad, 0xba, 0xab] {
            assert!(
                !western.as_bytes().contains(&hidden),
                "{hidden:#x} must stay invisible"
            );
        }
        assert!(has_glyph(Charset::Central, 'ł') && !has_glyph(Charset::Western, 'ł'));
        assert!(has_glyph(Charset::Western, 'å') && !has_glyph(Charset::Central, 'å'));
        assert!(has_glyph(Charset::Central, 'ý') && !has_glyph(Charset::Western, 'ý'));
    }

    #[test]
    fn central_set_covers_its_languages() {
        for (language, letters) in [
            ("Czech", "áčďéěíňóřšťúůýž"),
            ("Slovak", "áäčďéíĺľňóôŕšťúýž"),
            ("Polish", "ąćęłńóśźż"),
            ("Hungarian", "áéíóöőúüű"),
            ("Croatian", "čćđšž"),
            ("Romanian", "ăâîşţ"),
        ] {
            for letter in letters.chars().chain(letters.to_uppercase().chars()) {
                assert!(has_glyph(Charset::Central, letter), "{language}: {letter}");
            }
        }
    }

    #[test]
    fn only_original_atlases_are_replaced() {
        let ini = b"; Fonts\r\n\r\n[Font0]\r\nParams=15 16 0\r\nFont=fonts/tiepolo_black16.aim\r\n\r\n\
[Font1]\r\nParams=30 32 0\r\nFont=fonts/tiepolo_bold16.aim\r\n\r\n\
[Font3]\r\nType=Kerning\r\nParams=26 24 0\r\nFont=Fonts\\ElGreco24.AIM\r\n[Font4]\r\nParams=9 9 0\r\nFont=fonts/other.aim\r\n";
        let out = String::from_utf8(translate_ini(ini).unwrap()).unwrap();
        assert_eq!(
            out,
            "; Fonts\r\n\r\n[Font0]\r\nParams=15 16 0\r\nFont=fonts/tiepolo_black16.tga\r\n\r\n\
[Font1]\r\nParams=30 32 0\r\nFont=fonts/tiepolo_bold16.aim\r\n\r\n\
[Font3]\r\nType=Kerning\r\nParams=26 24 0\r\nFont=Fonts\\ElGreco24.tga\r\n[Font4]\r\nParams=9 9 0\r\nFont=fonts/other.aim\r\n"
        );
        assert!(translate_ini(b"[Font4]\nParams=9 9 0\nFont=fonts/other.aim\n").is_none());
    }

    #[test]
    fn extended_pictures_are_opened_as_the_original() {
        assert_eq!(
            archive_name(b"./Fonts\\ElGreco24.TGA").unwrap(),
            b"./Fonts\\ElGreco24.aim"
        );
        assert!(archive_name(b"images/feder0003.tga").is_none());
        assert!(archive_name(b"fonts/elgreco24.aim").is_none());
    }

    #[test]
    fn damaged_pictures_are_refused() {
        let whole = ATLASES[0].picture;
        assert!(expand(&whole[..whole.len() - 1]).is_none());
        assert!(expand(&whole[..10]).is_none());
        assert!(expand(&[0; 40]).is_none());
    }
}
