# macOS版Safariで青磁を使う

自分のSafariで日本語のページを青磁で読むには、配布ZIPのユーザースタイルシート（CSS）を使います。CSSにはRegularとBoldの両方が埋め込まれているので、OTFのインストールは不要です。

## 書体を選ぶ

三つのCSSから一つを選びます。本文と見出しには選んだ書体を使います。サイトの `serif` と `sans-serif` に応じて明朝とゴシックを切り替える設定はありません。

| 書体 | CSS |
| --- | --- |
| 青磁明朝 | `SeijiMincho.css` |
| 青磁ゴシック | `SeijiGothic.css` |
| 青磁丸ゴシック | `SeijiMaruGothic.css` |

1. [配布ページ](https://github.com/metasta/seiji-fonts/releases/latest)から青磁のZIPをダウンロードし、展開します。
2. Safariの「設定 → 詳細 → スタイルシート → その他」で、`Safari` フォルダにあるCSSを指定します。
3. ページを再読み込みします。[青空文庫『三国志 図南の巻』](https://www.aozora.gr.jp/cards/001562/files/52417_51068.html)では、冒頭の「帰」が「歸」の形になります。

更新するときは新しい版のCSSを選び直します。元の表示に戻すときは「スタイルシート」を元の設定に戻します。

## どの部分に適用されるか

CSSは、日本語と指定された本文、見出し、表、ルビなどを対象にします。対象の要素にサイトがフォントを指定した場合も、このCSSの指定が優先します。ただし、対象の内側にある別の要素にサイトが個別のフォントを指定した場合など、その部分はサイトのフォントで表示されることがあります。 [CSSでの指定の優先順位](https://www.w3.org/TR/css-cascade-5/#cascade-origin)

ナビゲーション、コード、ボタンや入力欄などは、このCSSで直接指定する対象から外れます。青空文庫の旧形式のページでは、サイトの情報と日本語の指定をもとに、本文を対象とします。

一部の文字だけ別のフォントになる場合は、[文字の収録範囲](coverage.md)を確認してください。

[Safariの詳細設定](https://support.apple.com/en-ie/guide/safari/ibrw1075/mac) · [WebKitのプライバシー保護](https://webkit.org/tracking-prevention/) · [自分のサイトに青磁を組み込む場合](webfonts.md)
