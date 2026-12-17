# フォント名と使い方

## 文書を青磁で組む

1. [配布ページ](https://github.com/metasta/seiji-fonts/releases)から青磁のZIPをダウンロードし、展開します。
2. 使いたい書体のOTFをインストールします。標準と太字を併用する場合は、ファイル名の末尾が `-Regular.otf` と `-Bold.otf` の2本を選びます。青磁明朝の標準の太さだけを使う場合は、`SeijiMincho-Regular.otf` だけで足ります。
3. アプリで文字を選択し、フォント一覧から下表の日本語名または英語名を選びます。「北国」の「国」が「國」の形で表示されることを確認してください。

| ファミリー名（日本語） | ファミリー名（英語） | PostScript名 |
| --- | --- | ---|
| 青磁明朝 | Seiji Mincho | `SeijiMincho-Regular`<br>`SeijiMincho-Bold` |
| 青磁ゴシック | Seiji Gothic | `SeijiGothic-Regular`<br>`SeijiGothic-Bold` |
| 青磁丸ゴシック | Seiji Maru Gothic | `SeijiMaruGothic-Regular`<br>`SeijiMaruGothic-Bold` |

「弁」のように複数の正字がある字には、[文脈に応じて字形を選ぶ機能](contextual-forms.md)があります。書き手が字形を指定できる字は、[異体字シーケンスの一覧](ivs.md)で確認できます。

## Webページを青磁で読む

ChromeやFirefoxでは、インストールしたフォントを既定フォントに指定できます。この設定は、ブラウザの既定フォントに任せた箇所に適用されます。サイトが独自にフォントを指定した箇所は、そのフォントで表示される場合があります。 [Chromeの設定](https://support.google.com/chrome/answer/96810?hl=ja)・[Firefoxの設定](https://support.mozilla.org/ja/kb/change-fonts-and-colors-websites-use)

macOS版Safariでは、配布ZIPにある[ユーザースタイルシートを設定](safari.md)します。

## 自分のWebページに青磁を使う

[Webフォントの利用方法](webfonts.md)に沿って配信用CSSを読み込みます。読者の端末に青磁をインストールする必要はありません。

[意図した表示にならないとき](known-issues.md) · [青磁の概要](../README.md)
