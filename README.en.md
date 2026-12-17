# Seiji / 青磁

[日本語](README.md)

Seiji is a family of Japanese typefaces for setting text in traditional kanji forms. Seiji Mincho, Seiji Gothic, and Seiji Maru Gothic each come in Regular and Bold.

[Specimens and live preview (Japanese)](https://metasta.github.io/back-in-type-continued/seiji/) · [Download the fonts](https://github.com/metasta/seiji-fonts/releases)

![The sentence 「北国の夏の夜明けは静かである。」 in all six Seiji fonts](seiji-specimen.png)

[Nakaya Ukichirō, Hachigatsu mikka no yume](https://www.aozora.gr.jp/cards/001569/files/59201_68743.html)

Type 国 and 静 as usual. Seiji displays 國 and 靜, as in the specimen above, while preserving the text you entered.

## Installation

Extract the release ZIP and install the OTF files for the styles and weights you want. Select Seiji Mincho, Seiji Gothic, or Seiji Maru Gothic in your application.

[Font names and setup](docs/usage.md) · [Reading in Safari](docs/safari.md) · [Using Seiji on your website](docs/webfonts.md) (guides in Japanese)

## Features

### Character coverage

All six fonts cover the full Jōyō and Jinmeiyō kanji lists and Level 1 of JIS X 0213. You can also enter traditional characters such as 辯, 辨, and 瓣 directly.

The fonts include kana, Latin, Greek, Cyrillic, Hangul, punctuation, box drawing characters, kanbun marks, and single-character era names from Meiji through Reiwa.

[Character coverage](docs/coverage.md) · [Kanji list](docs/kanji.txt) · [Other characters](docs/non-kanji.txt)

### Design and sources

All three designs follow [I.Ming Seiji’s criteria](https://github.com/epistularum/kanji-restoration#正字-criteria) for selecting kanji forms. A Mincho paragraph and a Gothic heading can use the same traditional forms while retaining the stroke shapes of each style.

| Design | Main kanji source | Main fullwidth kana source |
| --- | --- | --- |
| Seiji Mincho | 源流明朝 | しっぽり明朝 |
| Seiji Gothic | 源石ゴシック | 霧ゴシック |
| Seiji Maru Gothic | 源泉丸ゴシック | 霧ゴシック with rounded corners |

## Choosing between traditional forms

- **Contextual alternates (calt)** let the font choose a form from the surrounding text. For example, 弁論, 弁別, and 花弁 appear as 辯論, 辨別, and 花瓣.
- **Ideographic variation sequences (IVS)** let you specify a form yourself. For example, Seiji normally displays 余 as 餘. To show 余 as a first-person pronoun, copy `余󠄀` (U+4F59 followed by U+E0100).

## License

The [SIL Open Font License 1.1](OFL.txt) covers the OTF files, the fonts embedded in the Safari stylesheets, and the WOFF2 web fonts.

## Documentation in Japanese

- [Kanji selection and adjustments](docs/glyph-selection.md) · [Design sources](docs/sources.md)
- [Contextual alternates](docs/contextual-forms.md) · [Context dictionary](docs/context-dictionary.md) · [IVS examples and copyable sequences](docs/ivs.md)
- [Known issues](docs/known-issues.md) · [Release history](docs/changes.md)

Questions and bug reports are welcome on [GitHub Issues](https://github.com/metasta/seiji-fonts/issues).
