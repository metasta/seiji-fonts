# 青磁 / Seiji

[English](README.en.md)

青磁（せいじ）は、日本語を正字で組むためのフォントです。青磁明朝・青磁ゴシック・青磁丸ゴシックに、それぞれRegularとBoldがあります。

[書体を見る・試し書き](https://metasta.github.io/back-in-type-continued/seiji/) · [フォントをダウンロード](https://github.com/metasta/seiji-fonts/releases)

![「北国の夏の夜明けは静かである。」を青磁の6書体で組んだ見本](seiji-specimen.png)

[中谷宇吉郎『八月三日の夢』](https://www.aozora.gr.jp/cards/001569/files/59201_68743.html)

入力する文字は新字のままで、見本の「國」や「靜」などの字形を表示します。

## 利用方法

配布ZIPを展開し、使いたい書体とウェイトのOTFをインストールします。アプリのフォント一覧で「青磁明朝」「青磁ゴシック」「青磁丸ゴシック」から選びます。

[フォント名と使い方](docs/usage.md) · [Safariで使う](docs/safari.md) · [Webページに組み込む](docs/webfonts.md)

## 特色

### 収録範囲

**漢字**<br>
常用漢字、人名用漢字、JIS X 0213 の第1水準の漢字をすべて収録します。「辯」「辨」「瓣」などの正字も直接入力できます。

**漢字以外**<br>
かな、英数字、ギリシャ文字、キリル文字、ハングル、約物、罫線などを収録します。漢文訓読用記号や、明治から令和までの元号の組み文字も使えます。

[文字の収録範囲](docs/coverage.md)

### 字形の由来

本文を明朝、見出しをゴシックで組んでも、正字の基準は共通です。3書体とも[一点明朝正字の字形選定基準](https://github.com/epistularum/kanji-restoration#正字-criteria)に沿って漢字の形を決め、筆画の太さや形はそれぞれの書体に合わせました。

| 書体 | 漢字の主な素材 | 全角かなの主な素材 |
| --- | --- | --- |
| 青磁明朝 | 源流明朝 | しっぽり明朝 |
| 青磁ゴシック | 源石ゴシック | 霧ゴシック |
| 青磁丸ゴシック | 源泉丸ゴシック | 霧ゴシックの角を丸めたもの |

[漢字の字形選定と調整](docs/glyph-selection.md) · [字形の由来](docs/sources.md)

## 正字の組版を助ける二つの機能

- **[文脈による字形選択（calt）](docs/contextual-forms.md)**<br>
  フォントが前後の文字に応じて字形を選びます。「弁論」「弁別」「花弁」は、それぞれ「辯論」「辨別」「花瓣」と表示されます。
- **[異体字シーケンスによる字形指定（IVS）](docs/ivs.md)**<br>
  書き手が字形を指定できます。たとえば、「余」を「あまり」の意味では「餘」、一人称では「余」と書き分けられます。

## 使用許諾

青磁は[SIL Open Font License 1.1](OFL.txt)で配布します。Safari用CSSに埋め込んだフォントとWeb配信用のWOFF2にも同じライセンスが適用されます。

## 技術資料

- [文字の収録範囲](docs/coverage.md) · [漢字の字形選定と調整](docs/glyph-selection.md) · [字形の由来](docs/sources.md)
- [文脈による字形選択](docs/contextual-forms.md) · [文脈辞書](docs/context-dictionary.md) · [異体字シーケンスの一覧と入力方法](docs/ivs.md)
- [利用上の注意と既知の不具合](docs/known-issues.md) · [版ごとの変更点](docs/changes.md)

## ご意見・ご質問

ご意見やご質問、不具合のご報告は、[GitHub Issues](https://github.com/metasta/seiji-fonts/issues) にお気軽にお寄せください。
