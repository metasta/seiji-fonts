# Webフォントの配信と更新

このページは青磁の配信を管理する人向けです。自分のサイトに青磁を組み込む場合は[Webフォントの利用方法](webfonts.md)を参照してください。

## リリース時の自動更新

1. 公開前にリリースにフォントのZIPを1点添付します。タグが `v1.001` なら `Seiji-1.001.zip`、先行版なら `Seiji-1.001-preview.zip` の形式です。
2. リリースを公開すると、[Publish Web Fonts](../.github/workflows/publish-webfonts.yml) で分割版（`split`）のWOFF2とCSSが生成され、GitHub Pagesに公開されます。
3. [配信ページ](https://metasta.github.io/seiji-fonts/web/)と[配信情報](https://metasta.github.io/seiji-fonts/web/latest.json)で版と方式を確認します。[配信用CSS](https://metasta.github.io/seiji-fonts/web/latest.css)を別ドメインのページから読み込み、明朝・ゴシック・丸ゴシックが表示されることを確かめます。

自動更新では、先行版を含む公開済みリリースのうち、所定の形式のタグで版番号が最も大きいものが配信されます。過去の版を後から公開しても、その版に戻るとは限りません。

## 版や配信方式の手動指定

GitHubの **Actions → Publish Web Fonts → Run workflow** を開きます。ブランチは `main`、`tag` は配信したい公開済みタグを指定します。空欄にすると自動更新と同じ条件で選びます。既存のサイトを引き継ぐときは `initial_snapshot` をオフにします。

| mode | `latest.css` の参照元 | 生成・保持するファイル |
| --- | --- | --- |
| `split` | `releases/{版}/split-v1.css` | 分割版がなければ生成し、公開済みの全収録版も保持する |
| `full` | `releases/{版}/fonts.css` | 全収録版を配信し、公開済みの分割版も保持する。未公開の分割版は生成しない |

同じ版で分割版から全収録版へ戻すには、同じタグで `mode` を `full` にして実行します。再び `split` を指定しても、同じ版の公開済みCSSとWOFF2は両方残ります。分割方法を変更する場合は、既存ファイルを上書きせず、`split-v2` など別の名前で追加します。

GitHub Pagesには現在の版と直近の配信版2つまでを残します。以前のCSSがキャッシュに残る場合も、この範囲の版なら参照先を取得できます。公開後は自動更新と同じ項目を確認します。

## 1.100の配信目録を修復する

1.100のWebフォントの生成中に、配布ZIPのREADMEと `SHA256SUMS` を更新しました。このため、[配信目録](https://metasta.github.io/seiji-fonts/web/latest.json)に記録したZIPのハッシュと、[リリース](https://github.com/metasta/seiji-fonts/releases/tag/v1.100)にあるZIPのハッシュに差が生じました。この差が残る間は、紹介ページの更新時に配布版との照合でエラーになります。

配信目録の `version` が `v1.100` で、`releases` の `v1.100` にある `archive_sha256` が下表の「修復前」の値なら、次の手順で修復できます。「修復後」の値なら再実行は不要です。

| 配信目録 | 配布ZIPのSHA-256 |
| --- | --- |
| 修復前 | `07ca1cbb3dd7d7edaf269f543415c18530a8f9634b8c31f50dc110e9a0ce310e` |
| 修復後 | `83d899037987ffa3461b09895c25937b713ff45dae1b66be676fff5263f021dd` |

1. 修復用の変更を含む `main` をGitHubにpushします。
2. **Actions → Publish Web Fonts → Run workflow** で、ブランチに `main`、`tag` に `v1.100`、`mode` に `split` を指定します。**`initial_snapshot` はオフ**のまま実行します。
3. 配信の完了後に目録を再読み込みし、`archive_sha256` が修復後の値であることを確認します。「文字のつづき」のリポジトリで `./site verify seiji` を実行し、紹介ページと配布版を照合します。

修復の対象は上表の2つのZIPに限ります。配布ZIPのOTF 6本を全収録版・分割版の生成元と照合し、ライセンスと各配信ファイルも確認します。不一致の場合は配信を中止します。修復後も各版のWOFF2とCSSは同じURLで利用できます。

## 初めて配信するとき

1. リポジトリの **Settings → Pages** で **Source** に **GitHub Actions** を指定します。
2. **Settings → Environments → github-pages** に配備元の制限がある場合は、手動実行用の `main` とリリース用のタグから配備できることを確認します。
3. まだ配信サイトがない場合に限り、手動実行で `initial_snapshot` をオンにします。通常の実行で既存の配信履歴を取得できない場合は、公開前に処理が止まります。

[GitHub Pagesの公開元の設定](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [リリース公開のイベント](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#release)

## 文字の分割

書体とウェイトごとに、文字を次の3種類のファイルに分けます。

| ファイル | 収録する文字 |
| --- | --- |
| 基本 | かな・欧文・約物、文脈による字形選択に必要な文字、異体字シーケンスなど |
| 漢字 | 基本ファイルに含めた字を除き、[Google Fontsの日本語分割データ](../scripts/data/japanese-slices/README.md)をもとに分割。区分のない漢字は一つにまとめる |
| ハングル | 音節文字と声調記号（`U+302E`、`U+302F`）を同じファイルに収録 |

すべての書体・ウェイトで漢字の分け方は共通です。特定のサイトでの文字の出現頻度は分割の基準に含めません。結合文字は各ファイルにも収め、縦組み用字形や送り、使用許諾の情報を保持します。分割データのライセンスはApache License 2.0、フォントはSIL Open Font License 1.1です。

ページ内の文字の種類が多いと、必要なファイル数も多くなる場合があります。`split-v1.json` で各ファイルの収録範囲・容量・ハッシュを確認できます。分割後の表示を保証できないOpenType機能がある場合は、該当の書体・ウェイトだけ全収録版を配信し、理由を同ファイルに記録します。配布ZIPの検証失敗や不正なフォント情報は配信処理のエラーとなります。
