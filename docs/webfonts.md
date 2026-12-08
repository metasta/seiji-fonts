# 青磁のWebフォント

Webページで青磁を表示するには、HTMLの `head` で次のCSSを読み込みます。このURLのCSSは、青磁のWeb配信版が更新されるたびに新しいWOFF2を参照します。

```html
<link rel="stylesheet" href="https://metasta.github.io/seiji-fonts/web/latest.css">
```

表示箇所の `font-family` に、次の名前を指定します。各書体にRegular（400）とBold（700）があります。読み込み中は、`font-family` で後に指定した書体で表示します。

| 書体 | CSSのファミリー名 |
| --- | --- |
| 青磁明朝 | `Seiji Mincho` |
| 青磁ゴシック | `Seiji Gothic` |
| 青磁丸ゴシック | `Seiji Maru Gothic` |

既存の長雨との互換性のため、`Nagame Seiji` と `Nagame Seiji Sans` も指定できます。読み込まれるフォントは、それぞれ青磁明朝と青磁ゴシックです。

Web版の収録範囲とOpenType機能は、対応する版のOTFと共通です。公開中の版と使用許諾は配信ページで確認できます。 [青磁のWeb配信](https://metasta.github.io/seiji-fonts/web/)・[SIL Open Font License 1.1](../OFL.txt)

## 配信の運用

リリースには、先に配布ZIPを添付します。先行版は `Seiji-0.900-preview.zip`、正式版は `Seiji-1.000.zip` のような名前です。リリースを公開すると、Actionsの **Publish Web Fonts** がWOFF2を生成し、GitHub Pagesへ公開します。対象は先行版を含む公開済みリリースで、通常はタグの版番号が最大の版を配信します。

GitHub Pagesには、公開中の版と直近の配信版2つまでを収録します。古いCSSがキャッシュに残った場合も、そのCSSが指定する直前のWOFF2を取得できます。配信版を戻すには **Run workflow** で対象のタグを指定します。公開後は `latest.css` の表示と、少なくとも明朝・ゴシックのWOFF2の読み込みを確認します。

### 初回の設定

1. リポジトリの **Settings → Pages** で **Source** に **GitHub Actions** を指定します。
2. **Settings → Environments → github-pages** に配備元の制限がある場合は、**Deployment branches and tags** を **No restriction** にします。リリース公開の処理はタグから、手動実行は `main` から開始します。
3. **Actions → Publish Web Fonts → Run workflow** でブランチ `main` とタグ `v0.900` を指定します。
4. 配信ページとCSSを開き、別ドメインのページからWOFF2を読み込めることを確認します。その後、長雨の固定CSSを参照する版を配布します。

[GitHub Pagesの公開元の設定](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)・[リリース公開のイベント](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#release)
