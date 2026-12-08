# Grok Bot X operations team (by @ai_jitan)

[日本語は下にあります](#日本語)

## English

I'm Eetan ([@ai_jitan](https://x.com/ai_jitan)), a Japanese X creator who posts about Gemini Notebook and productivity. I built my X operations as a team of single-purpose bots on Grok Bot. Each bot has one job and its own instructions.

**Every bot reads, researches and writes drafts only. None of them posts, replies or likes on X.** I decide what goes out and post it myself.

This repository holds the real instructions I give each bot, the rules they follow, and the scripts behind the daily post ideas. The instructions are written in Japanese. They are the actual text, not summaries. Internal links and local paths have been removed.

Public note: [Grok Bot for X posting and analysis (2026-12-08)](https://x.com/ai_jitan/status/2130194271248785571)

### Four daily bots

| Bot | Time (JST) | What it does |
| --- | --- | --- |
| Xウォッチ君 (X Watch) | 07:00 | One morning report: a review of my posts from the previous day, plus an X watch (X product changes and official statements, useful explanations by individuals, Gemini Notebook topic candidates, Grok Bot usage tips). |
| リプ下書き君 (Reply Drafts) | 08:00 | Three reply drafts to other people's trending posts. Each draft comes with the target URL, why it was chosen, the text, and the character count. |
| Xつぶやき君 (Post Ideas) | 20:00 | Ten post ideas for the next day: 3 short posts, 2 long posts, 3 threads, 2 rankings. Built from an idea stock, a list of 50 opening lines, style rules and a duplicate check. |
| バズりポスト分析君 (Viral Post Analysis) | 18:00 | Picks posts with 100,000+ impressions and extracts reusable patterns into pattern cards. Also analyzes any link I send. |

### Additional bots for X production

These run only when I ask. They also never post.

| Bot | What it does |
| --- | --- |
| 図解ポスト君 (Diagram Posts) | Makes diagram images and hook options for the post text. Shows me what it will diagram before making it. |
| X記事制作bot (X Articles) | Plans long-form X articles and manages the writing. Claude Code writes the body. Includes the writing skill and reference files. |
| 動画作成bot (Video) | Makes short vertical intro videos for X articles, and videos for sponsored (PR) work. Shows me an outline first. |

### Daily flow

```mermaid
flowchart LR
  A["07:00 X Watch"] --> H
  B["08:00 Reply Drafts"] --> H
  C["18:00 Viral Post Analysis"] --> H
  D["20:00 Post Ideas (10)"] --> H
  H["Eetan reads, picks, edits"] --> P["Eetan posts on X"]
```

The bots hand their results to me, not to each other. Nothing is published until I do it.

How the daily post ideas are made:

```mermaid
flowchart TD
  S["Idea stock (cards)"] --> P["Pick 12 unused cards"]
  P --> G["Claude Code writes 10 ideas"]
  R["Style rules + 50 opening lines + judgment rules"] --> G
  G --> K["Automatic checks"]
  K --> V["Duplicate check against past posts"]
  V --> C["Candidates (drafts)"]
  C --> E["Eetan adopts or rejects"]
  E --> L["Posted log + feedback rules"]
```

### Rules every bot follows

- Never send or post on my behalf. Drafts only.
- Never invent experiences, numbers or names. Use only what could be confirmed.
- Numbers that can change are written only if the source was opened that day.
- New automation goes in this order: read only, draft, then run after I confirm. Posting and sending are never automated.
- A bot may ask another bot to do a task once, and the result is reported directly to me. Going back and forth many times and burning credits is not allowed.
- Never overwrite files. Save each change as a new version.

The excerpt of the rules is in [judgment_rules_excerpt.md](bots/x-tsubuyaki/judgment_rules_excerpt.md).

### Run the scripts on sample data

The parts of the daily pipeline that make no external calls (card selection, automatic checks, duplicate check, adoption log) run as they are. They use only the Python 3 standard library (tested on 3.13).

`data/stock.csv` is **fictional sample data**. My real idea stock and `thinking_core.md` are not included. Without `thinking_core.md` the scripts still run (it is treated as empty).

```bash
cd bots/x-tsubuyaki/scripts

# 1. Sample run: pick cards -> check ideas -> duplicate check (no Claude, no X)
python3 sample_run.py

# 2. Count the sample stock
python3 stock.py stats

# 3. Build the prompt for Claude Code, without generating anything
python3 run_daily.py --skip-claude --date 2026-12-09
#    -> writes ../runtime/prompt_filled.md

# 4. Check and import already-generated ideas (sample JSON) into candidates.csv
python3 run_daily.py --from-json ../data/sample_ideas.json --no-review --test --date 2026-12-09
#    -> appends to ../data/candidates.csv. Restore the header-only file after trying.
```

Running `run_daily.py` without `--skip-claude` or `--from-json` calls Claude Code (`claude -p`) to generate the ten ideas. That needs the `claude` command and your own idea stock.

### Not included

- Text of books and notes, my real idea stock, `thinking_core.md`
- Client communication, invoices, contacts
- Tokens, passwords, and links to private sheets, notes and folders

### License

All rights reserved. See [LICENSE](LICENSE). The text in this repository belongs to Eetan.

---

## 日本語

えーたん（X [@ai_jitan](https://x.com/ai_jitan)）が、Grok Bot でX運用の担当botを分けて作っています。1つのbotに1つの仕事だけを任せ、それぞれの指示文を持たせています。

**どのbotも、読む・調べる・下書きを出すところまでです。Xへの投稿、返信、いいねはしません。** 何を出すかは、えーたんが自分で決めて投稿します。

このリポジトリには、各botに実際に渡している指示文と、毎日の投稿案づくりで使っているプロンプト・ルール・スクリプトを入れています。役割の要約ではなく、運用で使っている文面そのものです。

公開告知: [Grok Botを使ったX発信＆分析術（2026-12-08）](https://x.com/ai_jitan/status/2130194271248785571)

### 毎日動く4体

| bot | 時刻（JST） | 仕事 | 指示文 |
| --- | --- | --- | --- |
| Xウォッチ君 | 朝7時 | 前日のえーたんのポストの振り返りと、朝のXウォッチ（X仕様変更と公式の発言、参考になる個人解説、Gemini Notebookのネタ候補、Grok Botの活用術）を1通で報告する | [bots/x-watch](bots/x-watch/instructions.md) |
| リプ下書き君 | 朝8時 | 伸びている他人の投稿へのリプ下書きを3本出す。対象URL、選んだ理由、本文、文字数を付ける | [bots/reply-drafts](bots/reply-drafts/instructions.md) |
| Xつぶやき君 | 夜8時 | 明日の投稿案を10本出す（短文3・長文2・ツリー3・ランキング2）。ネタ在庫、書き出し50選、文体ルール、重複チェックで作る | [bots/x-tsubuyaki](bots/x-tsubuyaki/README.md) |
| バズりポスト分析君 | 毎日18時 | 表示10万インプ以上の投稿から、真似できる「型」を抜き出して型カードにする。リンクを渡されたときも同じ型で分析する | [bots/buzz-analysis](bots/buzz-analysis/instructions.md) |

指示文は、各botの説明欄に入れている文章です。「あとから足した指示」には、日付つきで直した内容も残してあります。

### Xの制作で使っている追加の担当

毎日の4体とは別に、頼んだときだけ動く制作用のbotがあります。これらも投稿はしません。

| bot | 仕事 | 指示文 |
| --- | --- | --- |
| 図解ポスト君 | X用の図解画像と、投稿文のフック案を作る。中身はClaude Code、画像はCodexに任せ、作る前に何を図解するかを見せて確認を取る | [bots/zukai-post](bots/zukai-post/instructions.md) |
| X記事制作bot | X記事（長文）の構成案づくりと、執筆の進行。本文はClaude Codeが書く。執筆スキルと参照資料つき | [bots/x-article](bots/x-article/instructions.md) |
| 動画作成bot | X記事の紹介動画（縦型のループ動画）と、PR案件の動画を作る。作る前に構成案を見せる | [bots/video](bots/video/instructions.md) |

指示文の中に出てくる「えーのすけ」は、依頼の受付や進行管理をする窓口のGrok Botです。窓口の指示文はこのリポジトリに入れていません。

### 毎日の流れ

各botの結果は、bot同士ではなく、えーたんに届きます。えーたんが読んで、選んで、直して、自分で投稿します。上の英語セクションの図（Daily flow）が全体の流れです。

Xつぶやき君の10案づくりは、次の順です。

1. ネタ在庫（1カード＝1投稿分）から、未使用のカードを12枚選ぶ
2. 文体ルール、書き出し50選、判断ルールと一緒に、Claude Codeへ渡して10案を作らせる
3. 自動検査（「Gemini Notebook」の有無、書き出し、文字数、AIっぽい言い回しなど）
4. 投稿済み・案出し済みとの重複チェック
5. 候補として保存。えーたんが「採用」「不採用」を選ぶ
6. 採用は投稿済みへ、不採用は在庫カードが選ばれにくくなるよう記録する

### 共通のルール

すべてのbotは、作業前に「えーたんの判断ルール」を読みます。その中から、X運用に関わるものを抜き出したのが [judgment_rules_excerpt.md](bots/x-tsubuyaki/judgment_rules_excerpt.md) です。主なもの:

- えーたんの代わりに送信・投稿しない。メール・DM・X投稿・外部への返信は下書きまで
- 体験・数値・人名を創作しない。確認できた事実だけを使う
- 変わりうる数字は、その日ソースを開いて確認できたものだけ書く
- 新しい自動化は「読むだけ → 下書き → 確認してから実行」の順にする。送信・投稿の自動化はしない
- Bot同士で作業を依頼するのはOK（1回依頼し、結果はえーたんへ直接報告）。NGは、何往復もやり取りしてクレジットを消費すること
- ファイルは上書きせず、変更ごとに新しい版で保存する

### スクリプトを動かしてみる

手順は上の英語セクション「Run the scripts on sample data」にあるコマンドと同じです。`bots/x-tsubuyaki/scripts` で `python3 sample_run.py` を実行すると、サンプル在庫からのカード選別、自動検査、重複チェックが動きます。`data/stock.csv` は**架空のサンプル**で、実際のネタ在庫と `thinking_core.md` は入れていません（無くても動きます）。Claude Code を呼ぶ生成は、`claude` コマンドと自分のネタ在庫が必要です。

### ディレクトリ

```
bots/
  x-watch/          Xウォッチ君の指示文
  reply-drafts/     リプ下書き君の指示文
  x-tsubuyaki/      Xつぶやき君: プロンプト、ルール、手順書、scripts/、サンプルデータ
  buzz-analysis/    バズりポスト分析君の指示文
  zukai-post/       図解ポスト君の指示文
  x-article/        X記事制作bot: 指示文、執筆スキル、参照資料
  video/            動画作成bot: 指示文、紹介動画のスキル
```

### 入れていないもの

- 書籍・ノートの本文、ネタ在庫の実データ、`thinking_core.md`
- 案件のやり取り、請求、連絡先
- トークンやパスワード、非公開のシート・ノート・フォルダへのリンク

### ライセンス

All rights reserved。[LICENSE](LICENSE) を見てください。このリポジトリの文章は、えーたんのものです。
