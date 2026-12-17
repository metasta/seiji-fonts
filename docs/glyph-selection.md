# 漢字の字形選定と調整

青磁では、どの正字を表示するかを3書体で揃えています。たとえば「国」「静」は、本文を明朝で組んでも見出しをゴシックで組んでも、「國」「靜」と表示されます。

## 3書体に共通する基準

漢字の形は[一点明朝正字の字形選定基準](https://github.com/epistularum/kanji-restoration#正字-criteria)に沿って選びます。一点明朝正字を手本に、[それぞれの書体の素材](sources.md)で同じ筆画の構成を表します。

| 書体（Regular） | 国・静 | 走・起 |
| --- | :---: | :---: |
| 青磁明朝 | <img src="examples/mincho-56fd-9759.svg" width="160" alt="國と靜"> | <img src="examples/mincho-8d70-8d77.svg" width="160" alt="走と起の上部と下部"> |
| 青磁ゴシック | <img src="examples/gothic-56fd-9759.svg" width="160" alt="國と靜"> | <img src="examples/gothic-8d70-8d77.svg" width="160" alt="走と起の上部と下部"> |
| 青磁丸ゴシック | <img src="examples/marugothic-56fd-9759.svg" width="160" alt="國と靜"> | <img src="examples/marugothic-8d70-8d77.svg" width="160" alt="走と起の上部と下部"> |

[『傳承字形部件檢校表』1.37（本文111〜113頁）](https://github.com/ichitenfont/inheritedglyphs/blob/master/component_of_recom_inherited_glyphs-1.37.pdf)では、ほかの部品と混同しない範囲で、筆画の接触や分離をデザイン上の違いとして扱います。

青磁でも原則として、素材の筆画の接し方を生かします。ただし、筆画のまとまりを示すために手を加えた字もあります。表の「走」「起」では「走」の上の「土」と下の「龰」を離しました。

## 書体に合わせた調整

| 書体（Regular） | 海・河 | 白・口 |
| --- | :---: | :---: |
| 青磁明朝 | <img src="examples/mincho-6d77-6cb3.svg" width="160" alt="海と河のさんずい"> | <img src="examples/mincho-767d-53e3.svg" width="160" alt="白と口の下端"> |
| 青磁ゴシック | <img src="examples/gothic-6d77-6cb3.svg" width="160" alt="海と河のさんずい"> | <img src="examples/gothic-767d-53e3.svg" width="160" alt="白と口の下端"> |
| 青磁丸ゴシック | <img src="examples/marugothic-6d77-6cb3.svg" width="160" alt="海と河のさんずい"> | <img src="examples/marugothic-767d-53e3.svg" width="160" alt="白と口の下端"> |

- **青磁ゴシックのさんずい**　「海」「河」の三画目は、左下から右上に跳ね上げます。右上が書き始めに見えないよう、線の端の膨らみを取り除きました。
- **青磁丸ゴシックの下端**　「白」「口」などでは、縦画の下に突き出す部分を取り除き、角に丸みを付けました。字が小さく見えないよう、下の横画の位置や字の高さを調整しています。

## 一つの新字に複数の正字がある場合

「弁」には「辯」「辨」「瓣」などが対応します。青磁では通常の字形を「辯」とし、[文脈による字形選択](contextual-forms.md)で書き分けます。「弁」そのものの形が必要なときは[異体字シーケンス](ivs.md)で指定できます。

[文字の収録範囲](coverage.md) · [版ごとの変更点](changes.md)
