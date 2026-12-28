# フォント名とインストール手順

## 文書を青磁で組む

1. [配布ページ](https://github.com/metasta/seiji-fonts/releases)から青磁のZIPをダウンロードし、展開します。
2. 必要な書体のOTFをインストールします。標準と太字を併用する場合は、ファイル名の末尾が `-Regular.otf` と `-Bold.otf` の2本を選びます。青磁明朝の標準の太さなら、`SeijiMincho-Regular.otf` だけで足ります。
3. アプリで文字を選択し、フォント一覧から下表の日本語名または英語名を選びます。「北国」の「国」が「國」の形で表示されることを確認してください。

| ファミリー名（日本語） | ファミリー名（英語） | PostScript名 |
| --- | --- | ---|
| 青磁明朝 | Seiji Mincho | `SeijiMincho-Regular`<br>`SeijiMincho-Bold` |
| 青磁ゴシック | Seiji Gothic | `SeijiGothic-Regular`<br>`SeijiGothic-Bold` |
| 青磁丸ゴシック | Seiji Maru Gothic | `SeijiMaruGothic-Regular`<br>`SeijiMaruGothic-Bold` |

「弁」など複数の正字に対応する漢字では、[文脈に応じて字形が決まります](contextual-forms.md)。書き手が字形を指定できる字は、[異体字シーケンスの一覧](ivs.md)で確認できます。

Mac版Wordで「弁別」と「花弁」の「弁」が同じ形になる場合は、[文脈による字形選択を有効にします](contextual-forms.md#mac版wordで文脈による字形選択を有効にする)。

## Webページを青磁で読む

ChromeやFirefoxでは、インストールしたフォントを既定フォントに指定できます。この設定は、ブラウザの既定フォントに任せた箇所に適用されます。サイト側でフォントの指定がある箇所は、そのフォントで表示される場合があります。 [Chromeの設定](https://support.google.com/chrome/answer/96810?hl=ja)・[Firefoxの設定](https://support.mozilla.org/ja/kb/change-fonts-and-colors-websites-use)

macOS版Safariでは、配布ZIPにある[ユーザースタイルシートを設定](safari.md)します。

## 自分のWebページに青磁を組み込む

[Webフォントの利用方法](webfonts.md)を参照し、配信用CSSを読み込みます。読者の端末に青磁をインストールする必要はありません。

Safari用CSSに埋め込んだフォントとWeb配信用のWOFF2も、OTFと同じ[SIL Open Font License 1.1](../OFL.txt)で配布します。

[意図した表示にならないとき](known-issues.md) · [青磁の概要](../README.md)
