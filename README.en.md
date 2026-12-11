# Seiji / 青磁

[日本語](README.md)

Seiji is a family of Japanese typefaces for setting text in traditional kanji forms. Seiji Mincho, Seiji Gothic, and Seiji Maru Gothic each come in Regular and Bold.

[Specimens and live preview (Japanese)](https://metasta.github.io/back-in-type-continued/seiji/) · [Download the fonts](https://github.com/metasta/seiji-fonts/releases)

![The sentence 「北国の夏の夜明けは静かである。」 in all six Seiji fonts](seiji-specimen.png)

[Nakaya Ukichirō, Hachigatsu mikka no yume](https://www.aozora.gr.jp/cards/001569/files/59201_68743.html)

## Installation

Extract the release ZIP and install the OTF files for the typeface and weight you want. Install both OTF files if you use both Regular and Bold. The following table lists the family and PostScript names.

| English family name | Japanese family name | PostScript name |
| --- | --- | --- |
| Seiji Mincho | 青磁明朝 | `SeijiMincho-Regular`<br>`SeijiMincho-Bold` |
| Seiji Gothic | 青磁ゴシック | `SeijiGothic-Regular`<br>`SeijiGothic-Bold` |
| Seiji Maru Gothic | 青磁丸ゴシック | `SeijiMaruGothic-Regular`<br>`SeijiMaruGothic-Bold` |

Set Seiji as your browser’s default font to use it wherever a site relies on that default. In browsers without a default font picker, such as Safari on macOS, a user style sheet may let you apply the font.

The Seiji release ZIP includes CSS for Japanese page content. The guide explains how to apply it and which parts of a page it affects. [Safari setup and scope (Japanese)](docs/safari.md)

[Chrome settings](https://support.google.com/chrome/answer/96810?hl=en) · [Firefox settings](https://support.mozilla.org/en-US/kb/change-fonts-and-colors-websites-use) · [Safari settings](https://support.apple.com/en-ie/guide/safari/ibrw1075/mac) · [WebKit’s tracking prevention](https://webkit.org/tracking-prevention/)

To use Seiji on a website, load the stylesheet for the WOFF2 fonts. [Web font setup (Japanese)](docs/webfonts.md)

## Character coverage

Version 1.000 includes all jōyō and jinmeiyō kanji and all Level 1 kanji in JIS X 0213. The six fonts each cover 3,319 kanji, including the earlier direct-input additions and 〇 and 仝. The ZIP lists the characters and their code points in `収録漢字.txt`.

All six fonts also include 93 symbols containing kanji, such as ㈻ and ㊩, in traditional forms. The five Japanese era-name ligatures stack their two kanji in vertical text. Version 0.950 also includes 16 kanbun reading marks and horizontal and vertical forms of ㍿. See `収録記号.txt` in the release ZIP for the full list.

Seiji and Asebi Mincho share a core repertoire of 844 code points, including kana, punctuation, Greek and Cyrillic. Seiji Gothic and Seiji Maru Gothic also add extended Latin, phonetic symbols, combining marks, and other characters. [Changes in 1.000 (Japanese)](docs/changes-1.000.md)

## Glyph selection

The form considered standard for a kanji can vary by typeface. Seiji’s Mincho, Gothic, and Maru Gothic designs are intended for use together in the same document, so all three follow I.Ming Seiji’s glyph selection criteria. [I.Ming Seiji selection criteria](https://github.com/epistularum/kanji-restoration#正字-criteria)

[Kanji selection and adjustments (Japanese)](docs/glyph-selection.md)

## Distinguishing kanji that share a modern form

### Selecting forms with ideographic variation sequences

餘 (“remainder”) and 余 (a first-person pronoun) are distinct kanji that share the form 余 in modern Japanese. Seiji displays 余 as 餘 by default. To display the form 余 in an app that supports ideographic variation sequences (IVS), enter `余󠄀` (余, U+4F59, followed by variation selector U+E0100). The same selector specifies the first-person form 予 in `予󠄀`. This option covers 17 kanji in Seiji 0.950, including 余, 予, 缶, 胆, and 叱.

### Selecting forms automatically from context

辯, 辨, and 瓣 are distinct kanji that share the form 弁 in modern Japanese. 弁論 appears as 辯論 by default. With the OpenType `calt` feature enabled, 弁別 and 花弁 appear as 辨別 and 花瓣, respectively. The contextual rules in Seiji 0.950 cover nine kanji, including 弁, 芸, 台, and 余.

These rules apply to the character sequences registered in the font. A line break within a sequence can prevent a rule from applying, even when the app inserts the break automatically.

To get the intended forms regardless of line breaks, enter a supported kanji directly or specify the form with a supported IVS. Since Seiji 0.400, you can enter 23 additional characters directly, including 辯, 辨, and 瓣. Examples include 辯論, 辨別, and 花瓣. [Direct input, contextual rules, and variation sequences (Japanese)](docs/contextual-forms.md)

## Technical documentation

These documents are in Japanese.

- [Kanji, kana, and symbol coverage](docs/coverage.md)
- [Kanji selection and Seiji’s glyph design](docs/glyph-selection.md)
- [Contextual forms and ideographic variation sequences](docs/contextual-forms.md)
- [Safari setup and style sheet scope](docs/safari.md)
- [Known display limitations](docs/known-issues.md)

## License and sources

Seiji is distributed under the SIL Open Font License 1.1, including the fonts embedded in the Safari CSS and the WOFF2 web fonts. See `OFL.txt` for copyright notices and the license text. The release ZIP lists source URLs and SHA-256 hashes in `素材の出典.json`. [OFL.txt](OFL.txt)

Questions and bug reports are welcome on GitHub. [Issues](https://github.com/metasta/seiji-fonts/issues)
