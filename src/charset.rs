//! Which character a text byte of the game stands for.
//!
//! The game only knows bytes and draws the cell its character list names for each of
//! them (`files/font.rs`), so the character set belongs to the language. It follows the
//! Windows code page of the language's players: names they type arrive in that code page.
//!
//! Everything behind the tables works with Windows-1252 text. A table of another
//! character set is brought into that form once when it is loaded ([`Charset::recode`]):
//! `ł` is byte 0xB3 of Windows-1250 and becomes `³`, the Windows-1252 character of the
//! same byte.

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Charset {
    /// Windows-1252
    Western,
    /// Windows-1250
    Central,
}

/// Windows-1252 from 0x80 to 0x9F; from 0xA0 on it equals Unicode. Unassigned bytes are
/// the control characters Windows maps them to.
const WESTERN: [char; 32] = [
    '€', '\u{81}', '‚', 'ƒ', '„', '…', '†', '‡', 'ˆ', '‰', 'Š', '‹', 'Œ', '\u{8d}', 'Ž', '\u{8f}',
    '\u{90}', '‘', '’', '“', '”', '•', '–', '—', '˜', '™', 'š', '›', 'œ', '\u{9d}', 'ž', 'Ÿ',
];

/// Windows-1250 from 0x80 on.
const CENTRAL: &str = "€\u{81}‚\u{83}„…†‡\u{88}‰Š‹ŚŤŽŹ\u{90}‘’“”•–—\u{98}™š›śťžź\
\u{a0}ˇ˘Ł¤Ą¦§¨©Ş«¬\u{ad}®Ż°±˛ł´µ¶·¸ąş»Ľ˝ľż\
ŔÁÂĂÄĹĆÇČÉĘËĚÍÎĎĐŃŇÓÔŐÖ×ŘŮÚŰÜÝŢßŕáâăäĺćçčéęëěíîďđńňóôőö÷řůúűüýţ˙";

impl Charset {
    pub(crate) fn byte(self, character: char) -> Option<u8> {
        if character.is_ascii() {
            return Some(character as u8);
        }
        let index = match self {
            Self::Western => match character {
                '\u{a0}'..='\u{ff}' => return Some(character as u8),
                _ => WESTERN.iter().position(|c| *c == character)?,
            },
            Self::Central => CENTRAL.chars().position(|c| c == character)?,
        };
        Some(0x80 + index as u8)
    }

    /// `text` as the Windows-1252 text with the same bytes.
    pub(crate) fn recode(self, text: &str) -> Result<String, String> {
        text.chars()
            .map(|character| match self.byte(character) {
                Some(byte @ 0x80..=0x9f) => Ok(WESTERN[byte as usize - 0x80]),
                Some(byte) => Ok(byte as char),
                None => Err(format!("{character:?} is not in the {self:?} set: {text}")),
            })
            .collect()
    }

    /// Recodes the last column of a table; the others hold English text.
    /// The tables live as long as the game, so the copy is never freed.
    pub(crate) fn recode_table(self, table: &'static str) -> Result<&'static str, String> {
        if self == Self::Western {
            return Ok(table);
        }
        let mut out = String::with_capacity(table.len());
        for line in table.lines().filter(|line| !line.starts_with('#')) {
            match line.rsplit_once('\t') {
                Some((english, translation)) => {
                    out.push_str(english);
                    out.push('\t');
                    out.push_str(&self.recode(translation)?);
                }
                None => out.push_str(line),
            }
            out.push('\n');
        }
        Ok(Box::leak(out.into_boxed_str()))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn code_pages_have_the_windows_bytes() {
        assert_eq!(CENTRAL.chars().count(), 128);
        for (character, byte) in [
            ('Ą', 0xa5),
            ('Ć', 0xc6),
            ('Ę', 0xca),
            ('Ł', 0xa3),
            ('Ń', 0xd1),
            ('Ó', 0xd3),
            ('Ś', 0x8c),
            ('Ź', 0x8f),
            ('Ż', 0xaf),
            ('ą', 0xb9),
            ('ć', 0xe6),
            ('ę', 0xea),
            ('ł', 0xb3),
            ('ń', 0xf1),
            ('ó', 0xf3),
            ('ś', 0x9c),
            ('ź', 0x9f),
            ('ż', 0xbf),
        ] {
            assert_eq!(Charset::Central.byte(character), Some(byte), "{character}");
        }
        // The town names of the English files read the same in both.
        for character in "äöüÄÖÜß„”–…".chars() {
            assert_eq!(
                Charset::Central.byte(character),
                Charset::Western.byte(character)
            );
        }
        assert_eq!(Charset::Western.byte('ł'), None);
        assert_eq!(Charset::Central.byte('å'), None);
    }

    #[test]
    fn recoded_text_keeps_its_bytes() {
        let text = "Zażółć gęślą jaźń ŹŻ";
        let recoded = Charset::Central.recode(text).unwrap();
        let bytes: Vec<u8> = text
            .chars()
            .map(|c| Charset::Central.byte(c).unwrap())
            .collect();
        assert_eq!(crate::encode_cp1252(&recoded, "test").unwrap(), bytes);
        assert!(Charset::Central.recode("å").is_err());
        assert_eq!(
            Charset::Central.recode_table("# ł\n0x1\tà\tł\n").unwrap(),
            "0x1\tà\t³\n"
        );
    }
}
