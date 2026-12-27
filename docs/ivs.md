# 異体字シーケンスによる字形指定（IVS）

「余」は「あまり」の意味なら「餘」、一人称なら「余」と書き分けられます。青磁で「余」を単独で入力すると「餘」と表示されます。一人称の「余」を表示するには、次の文字をコピーして貼り付けてください。

`余󠄀`

コピーした文字列には「余」（`U+4F59`）と、字形を指定するための文字（異体字セレクタ `U+E0100`）が含まれます。漢字と直後のセレクタの組を**異体字シーケンス**（IVS）と呼びます。セレクタ自体は画面に表示されません。

## 字形を指定できる18字

「符号位置」は漢字の文字番号です。「通常」は漢字だけを入力したとき、「指定後」は「コピー用」の文字列を入力したときの表示です。見本は青磁明朝 Regular、対応する組は6本のフォントで共通です。セレクタは「芸」の四画の草冠を指定するときだけ `U+E0102`、ほかの17字は `U+E0100` です。

| 符号位置 | 通常 | 指定後 | コピー用 | セレクタ | 指定後の字形の用例・意味 |
| :---: | :---: | :---: | :---: | :---: | --- |
| `U+53F0` | <img src="ivs/53f0.svg" width="56" alt="臺"> | <img src="ivs/53f0-ivs.svg" width="56" alt="台"> | `台󠄀` | `U+E0100` | 三公を表す星の名。相手の手紙を指す「台書」などの敬語にも。 |
| `U+5F01` | <img src="ivs/5f01.svg" width="56" alt="辯"> | <img src="ivs/5f01-ivs.svg" width="56" alt="弁"> | `弁󠄀` | `U+E0100` | 冠。また、「武弁」の弁は武士の意。 |
| `U+4E88` | <img src="ivs/4e88.svg" width="56" alt="豫"> | <img src="ivs/4e88-ivs.svg" width="56" alt="予"> | `予󠄀` | `U+E0100` | 一人称の「われ」。また、「予奪」の予は授ける意。 |
| `U+4F59` | <img src="ivs/4f59.svg" width="56" alt="餘"> | <img src="ivs/4f59-ivs.svg" width="56" alt="余"> | `余󠄀` | `U+E0100` | 一人称の「われ」。 |
| `U+706F` | <img src="ivs/706f.svg" width="56" alt="燈"> | <img src="ivs/706f-ivs.svg" width="56" alt="灯"> | `灯󠄀` | `U+E0100` | 火勢の強い火。 |
| `U+53F1` | <img src="ivs/53f1.svg" width="56" alt="𠮟"> | <img src="ivs/53f1-ivs.svg" width="56" alt="叱"> | `叱󠄀` | `U+E0100` | 口を開くさま（カ）。 |
| `U+82B8` | <img src="ivs/82b8.svg" width="56" alt="藝"> | <img src="ivs/82b8-ivs.svg" width="56" alt="四画の草冠の芸"> | `芸󠄂` | **`U+E0102`** | 「芸香」の芸（ウン）は香草の名。草を刈る意もある。 |
| `U+6B20` | <img src="ivs/6b20.svg" width="56" alt="缺"> | <img src="ivs/6b20-ivs.svg" width="56" alt="欠"> | `欠󠄀` | `U+E0100` | あくび。例「欠伸」「欠申」。 |
| `U+4F53` | <img src="ivs/4f53.svg" width="56" alt="體"> | <img src="ivs/4f53-ivs.svg" width="56" alt="体"> | `体󠄀` | `U+E0100` | 粗末なこと、劣ること（ホン）。 |
| `U+62C5` | <img src="ivs/62c5.svg" width="56" alt="擔"> | <img src="ivs/62c5-ivs.svg" width="56" alt="担"> | `担󠄀` | `U+E0100` | 高く上がること（ケツ）。例「担撟」。 |
| `U+80C6` | <img src="ivs/80c6.svg" width="56" alt="膽"> | <img src="ivs/80c6-ivs.svg" width="56" alt="胆"> | `胆󠄀` | `U+E0100` | 肌脱ぎになること。例「肉胆」。 |
| `U+6D5C` | <img src="ivs/6d5c.svg" width="56" alt="濱"> | <img src="ivs/6d5c-ivs.svg" width="56" alt="浜"> | `浜󠄀` | `U+E0100` | 風や波を避けて舟を引き入れる水路。 |
| `U+7CF8` | <img src="ivs/7cf8.svg" width="56" alt="絲"> | <img src="ivs/7cf8-ivs.svg" width="56" alt="糸"> | `糸󠄀` | `U+E0100` | 細い糸、糸一筋（ベキ）。 |
| `U+7F36` | <img src="ivs/7f36.svg" width="56" alt="罐"> | <img src="ivs/7f36-ivs.svg" width="56" alt="缶"> | `缶󠄀` | `U+E0100` | 水や酒を入れるかめ。打楽器にもなる。 |
| `U+866B` | <img src="ivs/866b.svg" width="56" alt="蟲"> | <img src="ivs/866b-ivs.svg" width="56" alt="虫"> | `虫󠄀` | `U+E0100` | マムシ（キ）。 |
| `U+8695` | <img src="ivs/8695.svg" width="56" alt="蠶"> | <img src="ivs/8695-ivs.svg" width="56" alt="蚕"> | `蚕󠄀` | `U+E0100` | ミミズ（テン）。 |
| `U+8A3C` | <img src="ivs/8a3c.svg" width="56" alt="證"> | <img src="ivs/8a3c-ivs.svg" width="56" alt="証"> | `証󠄀` | `U+E0100` | いさめること。 |
| `U+4E98` | <img src="ivs/4e98.svg" width="56" alt="亙"> | <img src="ivs/4e98-ivs.svg" width="56" alt="亘"> | `亘󠄀` | `U+E0100` | 「亘」（セン）は、めぐる意。 |

「亘」「亙」の通常表示はどちらも「亙」です。中央に「日」を置く字形を指定するには、`亘󠄀` をコピーしてください。

## 文脈による字形選択との関係

IVSの指定が[文脈による字形選択](contextual-forms.md)に優先します。「弁」に表のセレクタを付けると、「花」の後でも字形は「弁」です。「花瓣」と表示したい場合は、`花瓣` と直接入力するか、文脈による字形選択を有効にして `花弁` と入力します。

## 指定した字形が出ないとき

IVSに対応したアプリで青磁を指定し、表の「コピー用」欄から再度貼り付けてください。貼り付け先でセレクタが取り除かれると指定が無効になります。

[Unicodeの異体字データベース（IVD）](https://www.unicode.org/ivd/)で各組の登録を確認できます。

## 語義の出典

語義は[馬酔木明朝の調査記録](https://github.com/metasta/asebi-mincho/blob/b6918463278b2691aa1d820c1e329c5e79c577c0/docs/ivs.md#語義の出典)に基づきます。「芸」「叱」「亘」を除く15字は『新字源 改訂版』を参照した[「二つ以上の旧字をもつ漢字」](https://metasta.github.io/asebi/annex/note.html)によります。

- **芸**　[『漢字ペディア』の「芸」](https://www.kanjipedia.jp/kanji/0000365500)
- **叱**　[『異體字字典』の「叱」](https://dict.variants.moe.edu.tw/dictView.jsp?ID=80365)・[文化審議会国語分科会の資料](https://www.bunka.go.jp/seisaku/bunkashingikai/kokugo/kokugo/kokugo_59/pdf/shiryo_2.pdf#page=54)
- **亘**　[馬酔木明朝の「𠄢」の調査記録](https://github.com/metasta/asebi-mincho/blob/b6918463278b2691aa1d820c1e329c5e79c577c0/docs/glyph-records/28.md#u20122)
