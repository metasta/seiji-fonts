# Webページに青磁を組み込む

自分のサイトで青磁を使うには、配信用CSSを読み込み、表示したい箇所にフォント名を指定します。読者の端末へのインストールは不要です。自分のSafariで他のサイトを読む場合は、[Safariの設定](safari.md)を参照してください。

## 本文を明朝、見出しをゴシックにする例

次の例をHTMLの `head` 内に置くと、`article` 内の本文が青磁明朝、`h1` と `h2` の見出しが青磁ゴシックのBoldになります。フォントを読み込むまでは、ブラウザが `serif` と `sans-serif` に割り当てたフォントで表示します。

```html
<link rel="stylesheet" href="https://metasta.github.io/seiji-fonts/web/latest.css">
<style>
  article {
    font-family: "Seiji Mincho", serif;
  }
  article h1, article h2 {
    font-family: "Seiji Gothic", sans-serif;
    font-weight: 700;
  }
</style>
```

3書体とも `font-weight` はRegularが `400`、Boldが `700` です。

| 書体 | CSSのファミリー名 |
| --- | --- |
| 青磁明朝 | `Seiji Mincho` |
| 青磁ゴシック | `Seiji Gothic` |
| 青磁丸ゴシック | `Seiji Maru Gothic` |

Tumblrテーマ「長雨」との互換性のため、`Nagame Seiji` と `Nagame Seiji Sans` も指定できます。読み込まれるフォントは、それぞれ青磁明朝と青磁ゴシックです。

## 更新と読み込み

`latest.css` は[配信中の版](https://metasta.github.io/seiji-fonts/web/)を参照します。新版の配信後、ブラウザのキャッシュが更新されると、同じHTMLで新しいフォントを使えます。

Web版の収録範囲とOpenType機能は、対応する版のOTFと共通です。分割版では、ページ内の文字に必要なWOFF2だけをブラウザが読み込みます。たとえば「花弁」を「花瓣」と表示するための文字と規則は、同じファイルに収めています。

### 版を固定する場合

配信中の版別CSSを指定できます。たとえば、分割版のタグが `v1.000` なら、CSSのパスは `web/releases/v1.000/split-v1.css` です。全収録版は同じディレクトリの `fonts.css` です。利用前に、その版と方式のCSSが公開されているか確認してください。

配信サイトに残るのは現在の版と直近の配信版2つまでです。版別のURLは古い版が配信対象から外れると使えなくなります。

[使用許諾](../OFL.txt) · [管理者向けの配信手順と分割の仕組み](webfont-publishing.md)
