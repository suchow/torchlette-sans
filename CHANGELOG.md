# Changelog

## v0.5.15 (2026-12-06)

- Latin text uses a narrower construction across all fourteen styles, with stem widths preserved. The build setting `LATIN_WIDTH=1` restores the previous width.
- The two f components sit farther apart in ff, ffi, ffl, and the optional fft ligature.
- Added a separate Latin A–Z petite-capital alphabet through pcap and c2pc. Accented petite letters, matching figures, and dedicated petite-capital kerning are not included.
- Completed mathematical script lowercase and added the double-struck lowercase alphabet.
- Added click letters, barred O and o, turned V and its lowercase form, and an initial set of box-drawing characters.

## v0.5.14 (2026-11-23)

- Accented Latin letters now have kerning against Cyrillic and Greek capitals, with clearance for accents. Some browsers do not apply kerning across script boundaries.
- Adjusted bracket kerning for accented Latin letters to preserve clearance around their marks, including ǐ beside ⟩.

## v0.5.13 (2026-11-16)

- New letters: Ǟ ǟ, Ǡ ǡ, Ȯ ȯ, and Ǭ ǭ for Livonian; Ǣ ǣ for Old English; Ǯ ǯ for Skolt Sami; Ǵ ǵ for Macedonian transliteration; Ǹ ǹ for Pinyin; and ǰ for transliterating Iranian and other languages. All have small capitals, kerning, and accents above and below, at every weight, upright and italic.
- Kerning fixed: from v0.4.0 to v0.5.12, the apostrophe and the right single quote beside Ǐ, Ǒ, ǒ, Ǔ, Ǖ, ǖ, Ǘ, ǘ, Ǚ, ǚ, Ǜ, ǜ, Ǩ, Ȟ, and ȩ were kerned twice and came too close to the accent. They are now kerned as they are beside the base letter.
- The small capitals of Đ, Ð, and Ŧ, and of đ, ð, and ŧ under smcp, have their bar across the stem. From v0.2.0 to v0.5.12, the bar sat above the letter.

## v0.5.12 (2026-11-15)

Letters for African languages such as Ewe, Akan, Hausa, and Fula: Ɔ ɔ, Ɛ ɛ, Ǝ ǝ, Ɣ ɣ, Ɩ ɩ, Ʊ ʊ, Ʋ ʋ, Ʒ ʒ, Ƙ ƙ, Ƥ ƥ, Ƭ ƭ, Ɲ ɲ, Ɖ ɖ, Ƀ ƀ, Ɨ ɨ, Ʉ ʉ, Ƿ ƿ, Ʇ ʇ, and Ꞌ ꞌ, with small capitals, kerning, and accents above and below, at every weight, upright and italic.

## v0.5.11 (2026-11-14)

- New letters and signs: the long s ſ, which small capitals turn into S; ℃, ℉, and ℗; and the bitcoin, new shekel, lari, and rupee signs ₿, ₪, ₾, and ₨.
- New punctuation: the two- and three-em dashes ⸺ and ⸻, the swung dash ⁓, the reversed quotation marks ‛ and ‟, ‱, the interrobang ‽, the hyphenation point ‧, ‼ and ⁇, the reversed question mark ⸮, and ⁑.
- New geometric shapes: triangles pointing four ways, black and white, large and small (▲ △ ▼ ▽ ◀ ◁ ▷ and ▴ ▵ ▾ ▿ ◂ ◃ ▹); ◆, ☆, ▪, ▫, ◦, and ◯; and the dotted circle ◌, which takes combining marks.
- New spaces and joiners: the en and em quads (U+2000, U+2001), the three-, four-, and six-per-em spaces (U+2004 to U+2006), the medium mathematical space (U+205F), the zero width no-break space (U+FEFF), and the zero width non-joiner and joiner (U+200C, U+200D).
- Kerning: Latin against Greek letters where an application sets them in one run, as in AΥ, TΟ, and Yα; the Vietnamese letters against Cyrillic; and accented letters against ⟨ and ⟩. The accented a's keep clear of T, V, W, and Y in the heavy weights and the italics.
- Mark attachment: accents above and below on ŋ, ə, ɓ, ɗ, ħ, đ, ð, ß, and the other letters that had no place for them; marks below on g, ø, and the Greek and Cyrillic letters that do not descend; and the ogonek on the Latin consonants that do not descend.
- Features: small capitals for ϑ, ϕ, ϖ, ϰ, ϱ, and ϵ (smcp) and for ϴ (c2sc), while the micro sign µ keeps its form; nalt turns the whole numbers 1 to 20 into the circled numbers ① to ⑳; and mgrk turns Σ, Π, and Δ into the math symbols ∑, ∏, and ∆.
- Windows programs that space lines by the win metrics, such as Notepad, no longer set lines far apart: usWinAscent and usWinDescent are 1100 and 480 (they were 3260 and 2780).
- 111 glyphs that no character, feature, or MATH entry reached are removed: unused sizes of the stretchy arrows and of the wide hat, and the numerators 6, 8, and 9 that no fraction uses.

## v0.5.10 (2026-11-14)

Kerning for the twelve Vietnamese forms of a (ạ ả ấ ầ ẩ ẫ ậ ắ ằ ẳ ẵ ặ), as in Tạ, Vậ, and Yấ, at every weight, upright and italic.

## v0.5.9 (2026-11-13)

- The zip now holds the specimen PDF, TorchletteSans-v0.5.9-specimen.pdf, beside OFL.txt, so the release has one download instead of two.
- The fonts are those of v0.5.8 with the version set to 0.509; no glyph, metric, or feature changed.

## v0.5.8 (2026-11-12)

- locl for Romanian, Azerbaijani, Crimean Tatar, Kazakh, and Tatar: Romanian gets S and T with a comma below in place of the cedilla, and the four Turkic languages get the i that keeps its dot, as in Turkish.
- Every glyph but .notdef has a GDEF glyph class, among them the 313 glyphs Mulish left unclassed.
- frac changes only the digits on either side of a slash, so a lone 7, the 7 of "7 1/2", and the slash of "and/or" stay as they are.
- Г Ѓ Ґ Ғ and У Ў Ӯ Ӱ Ӳ kern against punctuation as T and Y do.
- dlig turns on the Th and th ligatures, which ss01 and ss03 already had.
- make release and make check in source/ rebuild the release and compare it with fonts/, and the web fonts now come out the same byte for byte on every build.

## v0.5.7 (2026-11-11)

The leftwards arrow with tip upwards (⬑, U+2B11), at every weight, upright and italic.

## v0.5.6 (2026-11-10)

Circle arrows with centred heads, and more room around the old-style multiplication sign.

## v0.5.4 (2026-11-06)

Cleaner heavy vector marks, version numbers inside the fonts, and a PDF specimen.

## v0.5.3 (2026-11-06)

Ten random forms of the vector word mark.

## v0.5.2 (2026-11-06)

Thicker e crossbar in the heavier weights.

## v0.5.1 (2026-11-06)

Fixes ⋠ in heavier italics.

## v0.5.0 (2026-11-05)

Math: display integrals, negated relations, big operators, stretchy arrows, larger brackets and braces, and gapless radicals. Slashed lone zeros and a gradients ligature.

## v0.4.0 (2026-11-05)

Torchlette Sans v0.4.0 adds expanded mathematical typesetting, including display operators, radicals, stretchy delimiters, accents, primes and additional symbols, alongside apostrophe kerning and a refreshed specimen.

## v0.3.0 (2026-11-03)

[Download the 119-page specimen PDF](https://github.com/suchow/torchlette-sans/releases/download/v0.3.0/torchlette-sans-v0.3-specimen.pdf)

Torchlette Sans v0.3.0 includes 14 static faces, their WOFF2 web subsets, variable TTF and WOFF2 fonts, and a revised 119-page specimen PDF.

## v0.2.0 (2026-11-03)

No notes were published with this release.
