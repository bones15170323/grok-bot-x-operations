---
name: eetan_x_article
description: 【X記事はまずこれ】えーたん（@ai_jitan）のX（旧Twitter）長文記事を、本人の声と想いで書く・リライトする・構成する専用スキル。X記事／X長文／記事化／下書き／リライト／構成案の依頼では、x_article_workflow・buzz_style・buzz_voice・eetan_note_articleより優先してこれを使う。`/eetan_x_article refresh` で新しい過去記事を反映。
---

# えーたん X記事スキル

目指すのは「ルールを守った文章」ではなく「えーたんが書いたとしか思えない文章」。下の資料は感覚をつかむためのもので、チェックリストではない。

## 流れ
1. **ネタとタイプを決める**。references/beliefs.md で「誰の、何のために書くか」を確かめる。
2. **お手本を読む**。references/examples.md から、タイプが近い過去記事を1本だけ選んで読み、語り口と運びを体に入れる（文はコピーしない）。
3. **構成**。references/structures.md を参考に。承認済みの構成があればそれに従う。
4. **下書き**。references/voice.md の空気感で、えーたん本人として書く。
5. **読み直し**。references/ng_words.md と references/anti_ai_quality.md の匂いがしたら書き直す。声に出して、えーたんが言わなそうな文を消す。理由を番号で足しただけの厚み、章末の授業つなぎ、まとめの番号リストは残さない。
6. **事実確認**。体験談・数字は materials/master_databank.md にあるものだけ。仕様は skills/eetan_note_article/references/facts.md か公式で確認。確かめられないことは作らず【要検証：〇〇】で残す。
7. **仕上げ**。/yomiyasu で推敲。
8. **保存**。outputs/x_articles/YYYYMMDD_タイトル_vN.md に新規保存（上書きしない）。

## refresh
新しい記事を materials/_sources/past_posts/ に入れたら、その記事だけ読み、examples.md に1行追加。voice.md・structures.md は「今までにない良さ」があったときだけ短く足す。thinking を書き換えたときだけ beliefs.md を見直す。
