# 青磁 / Seiji

[English](README.en.md)

青磁（せいじ）は、日本語を正字（旧字）で表示するためのフォントです。青磁明朝・青磁ゴシック・青磁丸ゴシックの3書体に、それぞれRegularとBoldがあります。

[書体を見る](https://metasta.github.io/back-in-type-continued/seiji/) · [ダウンロード](https://github.com/metasta/seiji-fonts/releases)

![「北国の夏の夜明けは静かである。」を明朝・ゴシック・丸ゴシックのRegularとBoldで組んだ見本](seiji-specimen.png)

[中谷宇吉郎『八月三日の夢』](https://www.aozora.gr.jp/cards/001569/files/59201_68743.html)

「国」「静」と新字で入力すると、見本の「國」「靜」の字形で表示されます。

## 利用方法

配布ZIPを展開し、必要な書体とウェイトのOTFをインストールします。

[フォント名とインストール手順](docs/usage.md) · [Safariの設定](docs/safari.md) · [Webフォントの利用方法](docs/webfonts.md)

## 特色

### 収録範囲

**漢字**<br>
常用漢字、人名用漢字、JIS X 0213 の第1水準から第3水準までの漢字をすべて収録します。

**漢字以外**<br>
かな、英数字、ギリシャ文字、キリル文字、ハングル、約物、罫線などを収録します。漢文訓読用記号や、明治から令和までの元号の組み文字も含みます。

[文字の収録範囲](docs/coverage.md)

### 字形の由来

3書体とも[一点明朝正字の字形選定基準](https://github.com/epistularum/kanji-restoration#正字-criteria)に基づき、漢字の形を定めました。

| 書体 | 漢字の主な素材 | 全角かなの主な素材 |
| --- | --- | --- |
| 青磁明朝 | 源流明朝 | しっぽり明朝 |
| 青磁ゴシック | 源石ゴシック | 霧ゴシック |
| 青磁丸ゴシック | 源泉丸ゴシック | 霧ゴシックの角を丸めたもの |

[漢字の字形選定と調整](docs/glyph-selection.md) · [字形の由来](docs/sources.md)

## 正字（旧字）の表示を助ける二つの機能

- **[文脈による字形選択（calt）](docs/contextual-forms.md)**<br>
  前後の文字に応じて、字の表示が変化します。「弁論」「弁別」「花弁」は「**辯**論」「**辨**別」「花**瓣**」と表示されます。
- **[異体字シーケンスによる字形指定（IVS）](docs/ivs.md)**<br>
  異体字セレクタを使用し、語を区別して入力できます。「余」は通常「餘」と表示されますが、異体字セレクタをつけると「**余**」と表示されます。

## 使用許諾

青磁は[SIL Open Font License 1.1](OFL.txt)で配布します。

## 関連資料

[文脈辞書](docs/context-dictionary.md) · [利用上の注意と既知の不具合](docs/known-issues.md) · [版ごとの変更点](docs/changes.md)

## ご意見・ご質問

ご意見やご質問、不具合のご報告は、[GitHub Issues](https://github.com/metasta/seiji-fonts/issues) にお気軽にお寄せください。
