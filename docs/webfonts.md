# 青磁のWebフォント

Webページで青磁を表示するには、HTMLの `head` で次のCSSを読み込みます。このURLのCSSは、公開中の配信版と配信方式に対応するWOFF2を参照します。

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

Web版の収録範囲とOpenType機能は、対応する版のOTFと共通です。分割CSSでは、ブラウザーがページに必要な文字を含むファイルだけを読み込みます。HTMLや `font-family` の指定を変える必要はありません。公開中の版と使用許諾は配信ページで確認できます。 [青磁のWeb配信](https://metasta.github.io/seiji-fonts/web/)・[SIL Open Font License 1.1](../OFL.txt)

## 文字の分割

分割版を選ぶと、`latest.css` は、書体と字重ごとに、基本ファイル、漢字の分割ファイル、ハングルの専用ファイルを参照します。基本ファイルには仮名・欧文・約物のほか、文脈依存の字形選択に必要な文字と、収録済みの異体字シーケンスをまとめています。たとえば「花弁」の字形を選ぶ規則が、ファイルの境界で働かなくなることを防ぎます。縦組み用の字形、字幅、縦方向のメトリクス、使用許諾の情報も保持します。結合文字は各ファイルにも収録し、漢字と結合文字を同じフォントで組めるようにしています。青磁1.001では、ハングルの音節文字と声調記号（U+302E、U+302F）を同じファイルに収録し、両者を組み合わせたときの位置を保ちます。

漢字は、書体・字重を問わず既存の分割区分を使います。特定のブログや本文の頻度を使った調整、頻出漢字を大きな基本ファイルへまとめ直す処理は行いません。青磁に収録されていない文字を除き、字形を守るために同じファイルへ置く必要がある文字だけを基本ファイルへ移します。分割データにない漢字が追加された場合は、それらを一つのファイルへまとめます。

漢字の分け方には、Google Fontsで公開されている日本語の分割データを利用しています。分割データはApache License 2.0、青磁のフォント自体は従来どおりSIL Open Font License 1.1です。出典とライセンスは `scripts/data/japanese-slices/` にあります。

ページ内の文字の種類が多いと、必要なファイルも増えます。分割は、すべてのページで必ず通信量が減ることを保証するものではありません。字形の安全性を確認できないOpenType機能が将来追加された場合、その書体・字重には全収録のWOFF2を使い、理由を分割版のマニフェストに記録します。配布ZIPの検証失敗や不正なフォント情報は、配信処理の失敗として扱います。

### 版を固定する場合

分割版を固定する場合は、次のように指定します。

```html
<link rel="stylesheet" href="https://metasta.github.io/seiji-fonts/web/releases/v0.900/split-v1.css">
```

既存の `releases/v0.900/fonts.css` は全収録版のまま保持します。分割版へ切り替えても、以前のCSSが参照していた全収録ファイルは置き換えません。分割方法を変える場合は `split-v2` のように別の名前で追加します。

## 配信の運用

リリースには、先に配布ZIPを添付します。先行版は `Seiji-0.900-preview.zip`、正式版は `Seiji-1.000.zip` のような名前です。リリースを公開すると、Actionsの **Publish Web Fonts** がWOFF2を生成し、GitHub Pagesへ公開します。対象は先行版を含む公開済みリリースで、通常はタグの版番号が最大の版を配信します。リリース公開からの自動実行では分割版（`split`）を選びます。

GitHub Pagesには、公開中の版と直近の配信版2つまでを収録します。古いCSSがキャッシュに残った場合も、そのCSSが指定する直前のWOFF2を取得できます。配信版を戻すには **Run workflow** で対象のタグを指定します。公開後は `latest.css` の表示と、少なくとも明朝・ゴシックのWOFF2の読み込みを確認します。分割版の `split-v1.json` では、各ファイルの収録範囲・容量・ハッシュと、全収録版へ戻した書体の理由を確認できます。

### 分割版と全収録版の切り替え

**Actions → Publish Web Fonts → Run workflow** では、`mode` で配信方式を選べます。既定値は `split` です。

| mode | `latest.css` の参照元 | 生成・保持するファイル |
| --- | --- | --- |
| `split` | `releases/{版}/split-v1.css` | 分割版がなければ生成し、公開済みの全収録版も保持する |
| `full` | `releases/{版}/fonts.css` | 全収録版を使い、公開済みの分割版も保持する。未公開の分割版は生成しない |

たとえば `v0.900` の分割版から全収録版へ戻す場合は、ブランチ `main`、`tag` に `v0.900`、`mode` に `full` を指定します。`initial_snapshot` はOFFのまま実行します。再び分割版を使うときは、同じタグで `mode` を `split` にします。

切り替えでは `latest.css` の参照元と、配信ページ・`latest.json` の方式表示を更新します。同じ版の公開済みCSSとWOFF2は両方とも残すため、切り替え前のCSSがキャッシュにあっても参照先を取得できます。配信ページで現在の方式を、`latest.json` の `mode` で `split` または `full` を確認できます。

### 初回の設定

1. リポジトリの **Settings → Pages** で **Source** に **GitHub Actions** を指定します。
2. **Settings → Environments → github-pages** に配備元の制限がある場合は、**Deployment branches and tags** を **No restriction** にします。リリース公開の処理はタグから、手動実行は `main` から開始します。
3. **Actions → Publish Web Fonts → Run workflow** でブランチ `main`、タグ `v0.900`、配信方式 `mode` を指定します。まだWeb配信を一度も公開していない場合だけ、**initial_snapshot** をONにします。配信済みのサイトがある場合はOFFのままにします。既存サイトの配信履歴を取得できない場合、処理は公開前に停止します。
4. 配信ページとCSSを開き、別ドメインのページからWOFF2を読み込めることを確認します。その後、長雨の固定CSSを参照する版を配布します。

[GitHub Pagesの公開元の設定](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)・[リリース公開のイベント](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#release)
