# えーたん 毎日X投稿案（Gemini Notebook × 業務効率化）— ネタ在庫方式 v2

1日5投稿を目指す。毎日、box上の Claude Code（`claude -p`、モデル `claude-opus-5-5`）が **10案**（短文3・長文2・ツリー3・ランキング2）を作り、えーたんが5つ選んで投稿する。
**Xへの投稿・下書きはしない。** `~/.claude/settings.json` などClaude Codeの設定は変更しない（`claude`にはコマンドラインのフラグだけ渡す）。

> **公開版の範囲**: このファイルは実運用の手順書そのまま（シートやフォルダの場所は書いていない）。公開版 `scripts/` に入っているのは `run_daily.py` `checks.py` `dedupe.py` `stock.py` `review_pass.py` `adopt.py` `apply_ideas.py` `sheet_sync.py` `claude_call.py` `xlib.py` だけ。`prep_sources.py` `extract_run.py` `core_check.py` `core_rebuild.py` `rules_for_prompt.py` `update_feedback.py` `make_*_xlsx.py` `analyze_trees.py` `tag_surprise.py` は、書籍・Brain・非公開の資料を読むため入れていない。`data/stock.csv` は架空のサンプル、`thinking_core.md` は入れていない（無ければ空で動く）。動かし方は `README.md` を参照。

## 仕組み（クレジットを抑えつつ、被らず、ソースを網羅的に使う）
```
 [初回だけ]  書籍・Brain・X記事・バズ期ツリー ──(prep_sources.py → extract_run.py: claude -p がチャンクごとに)──▶ ネタカード(1カード=1ポスト分) ──▶ ネタ在庫 data/stock.csv ＋ シート「ネタ在庫」
 [毎日]      在庫から未使用カード12枚(出典・カテゴリ分散) ＋ thinking_core.md ＋ hooks_50.md ＋ 判断ルール ＋ 投稿済み/案出し済みの要約だけ ──▶ claude -p ──▶ 10案JSON
             ──▶ 重複チェック(dedupe.py) ──▶ data/candidates.csv ──▶ シート「候補」
 [採用後]    adopt.py: 「採用」の行を投稿済みへ。「不採用」の行は在庫カードの不採用回数を増やして選ばれにくくする
```
元ソース（書籍・X記事・Brainの全文）は**毎日は読まない**。毎日読むのはカード12枚＋要約だけ（入力は約1.6万トークン）。

## シート
Googleスプレッドシート「X投稿ログ」を使っている（公開版には入れていない）。
タブ: `ネタ在庫` / `候補` / `投稿済み`（ローカルミラー: `data/stock.csv`, `data/candidates.csv`, `data/posted.csv`）。
列の追加: 候補は A〜N（`作成日`…`重複チェック結果`, I`採用`（選定中／採用／不採用のプルダウン）, J`理由`, `ネタID`, `読者が得るもの`, `書き出し番号`, `要確認`）。新しい案の採用は「選定中」。投稿済みに `ネタID, 書き出し番号`。ネタ在庫の Q 列は `不採用回数`。
**box のスクリプトは Sheets API を呼べない**（ローカルCSVまで）。シートへの反映は Grok Bot（えーのすけ）が Google Sheets コネクタで行う → `sheet_sync.py` が反映する範囲・値を出す。追記は `append_rows` ではなく `write_range` で『次の空き行』に書く（append が1001行目に落ちる問題の回避）。

## 毎日の手順
1. `./run_daily.sh`（テスト: `./run_daily.sh --test` / 日付指定: `--date 2026-11-30`）→ `data/candidates.csv` に10案、`runtime/out/sheet_rows_YYYYMMDD.json` に貼り付け用の値。
2. えーのすけ: `python3 sheet_sync.py append candidates` が出す `range` / `values` を `write_range`（parseInput=true）でシート「候補」へ。反映後 `python3 sheet_sync.py mark candidates`。
3. えーたんが候補タブの I 列で「採用」「不採用」を選び、必要なら J 列「理由」を書く → `python3 adopt.py --date 2026-11-29`（番号指定するなら `--nos 2,3,5,7,9`、シートCSVなら `--from-sheet`）。「採用」は投稿済みへ追加。「不採用」はネタ在庫の不採用回数を加算。`python3 sheet_sync.py usage` の行をネタ在庫タブの `使用回数/最終使用日/不採用回数`(O:Q)へ反映 → `mark usage`。理由の生テキストは毎日の生成に渡さず、`data/feedback_rules.md` の要約だけを読む（要約の更新は `update_feedback.py`。週1回、または新しい理由が5件以上のとき）。
4. 投稿後、投稿URL・インプ・いいねを「投稿済み」に記入（built-in Xで取得して埋める）。

## 重複チェック（dedupe.py）
ネタID一致（投稿済み→NG／案出し済み→注意）→ 在庫クラスタ（似たカードを束ねたもの）→ キーワード・要約の類似（bigram Jaccard）→ 同日の他案との類似。結果は `OK / 注意: … / NG: …`。選別時にも、使用済みクラスタ・直近21日の案出しカードは候補から外す。同じネタでも切り口・形式を変えるなら使ってよい（えーたんが判断）。

## 品質基準（daily_prompt.md に入っている）
薄い案NG（数字・実績の羅列だけはダメ。ダメ例入り）／各案に「読者が得るもの」を明記し自己チェック→薄い案は作り直し／長文は1,500〜3,000字のエッセイ（短文では語りきれない熱量。体験・感情・転機とGemini Notebookのすばらしさ。手順・■見出し・コピペ用プロンプトはツリーの役割）／短文は「思想型（短文化できる主張リスト）」か「意外な活用法型」／書き出しは `hooks_50.md` から**必ず**選び、番号を `書き出し番号` に記録（直近7日は避ける。空だと自動検査で【エラー】）／**全投稿の本文（ツリー・ランキングは親ポスト）に「Gemini Notebook」必須**／**「Gem」は使わず「スキル」と書く**（提供終了。Gemini / Gemini Notebook は可）。

カード選別（`stock.select_cards`）は書籍を毎日約4割以上（既定5/12枚、使用回数の少ないものから）。Gemini Notebookと無関係なカード（Gem単体・他ツールだけ等）は、組み合わせ可能なものだけ使う。

## 2段階生成（v3・2026-11-29追加）
1段目: `daily_prompt.md`（新ツリー/ランキング基準＋見本、文体ルールv2、書き出し必須）で10案。
2段目: `review_pass.py` が全10案を「えーたんの実際のバズ投稿・ツリー見本」と比べて 熱量/AIっぽさ/深さ を採点し、薄い・淡々・自動検査NGの案だけ書き直す（長文は冒頭のみ）。`--no-review` で省略可。
自動検査は `checks.py`（ツリー各リプ220字以上＝プロンプト入り350字以上、親120〜320字、総ポスト6〜9、出力イメージ・なぜ効くか・橋渡し有無、ランキング親450〜1100字・各順位70字以上・1位リプ500字以上、熱量語・AIっぽい言い回し・hook_no）。結果は `要確認` 列へ。
基準の根拠: `cache/tree_quality.md`（バズ期ツリー実測。`analyze_trees.py` で再生成）、`cache/style_rules.md`（口ぐせ・感嘆語・絵文字・ビフォーアフター）。
特定案だけ書き直す: `python3 review_pass.py --ideas runtime/out/ideas_YYYYMMDD.json --force 1,2,3 --out runtime/out/ideas_YYYYMMDD_v2.json` → `python3 apply_ideas.py --date YYYY-MM-DD --ideas <out> --numbers 1,2,3`。
長い本文のシート反映: `python3 make_rows_xlsx.py YYYY-MM-DD` → UploadFile(変換) → `copy_sheet_to_another_spreadsheet` → `batch_update` の copyPaste(PASTE_VALUES) で候補の次の空き行へ → 一時タブ削除。

## ファイル
| パス | 内容 |
|---|---|
| `run_daily.py` / `run_daily.sh` | 毎日の実行（`run_daily_v1_20261128.py` は旧版） |
| `daily_prompt.md` | 毎日のプロンプト（`{{...}}` を差し込み。旧版 `daily_prompt_v1_20261128.md`） |
| `thinking_core.md` | えーたんの思考・価値観・発信スタンスの圧縮版＋短文化できる主張リスト（元の「絶対見て」5ページ）。毎日はこれだけ読む |
| `core_rebuild.py` / `core_check.py` / `core_raw/` / `data/core_pages_meta.json` | 元5ページが**更新された時だけ**要約を作り直す（`core_check.py`で最終編集日時を比較） |
| `hooks_50.md` | 書き出しの型50選（書き起こし済み・50行。`xlib.load_hooks` が読む。`要事実確認`は事実に合うときだけ） |
| `checks.py` / `review_pass.py` / `claude_call.py` / `apply_ideas.py` | 自動検査／2段目の編集者チェック／claude -p共通呼び出し／書き直し案をCSVへ反映 |
| `analyze_trees.py` → `cache/tree_quality.md`、`data/tree_txt/NN.txt`、`data/tree_metrics.json` | バズ期ツリーの実測分析（親ポストのX実績を突合）と見本全文 |
| `cache/growing_patterns.md` / `cache/style_rules.md` | 伸びる型の要点／文体ルールv2（旧版 `style_rules_v1_20261129.md`。編集するとプロンプトに自動挿入） |
| `data/rules_for_prompt.md` ← `rules_for_prompt.py` | 判断ルールのうちX投稿案に関係する有効ルール |
| `prep_sources.py` → `extract_prompt.md` / `extract_run.py` → `data/extract/*.json` | 在庫づくり（初回/新ソース追加時） |
| `stock.py` | `build`（在庫CSV生成・クラスタ・使用回数再計算）/ `stats` / カード選別 |
| `tag_surprise.py` | 「意外な活用法」カテゴリの付与（増分） |
| `dedupe.py` / `adopt.py` / `sheet_sync.py` | 重複チェック／採用の記録／シート反映の差分出し |
| `data/catalog_all.csv`, `tree_posts.json` ほか | ソース目録・ツリー原本のローカルコピー |
| `logs/usage.jsonl` | 毎回のトークン・費用の記録 |

## 新しいソースを在庫に足す
- 新しいX記事: 入力用のフォルダに追加（毎晩の自動追加先）→ `python3 prep_sources.py`（既存チャンクは同名で上書きされるので、追加分だけ欲しいときは `extract_run.py --only <chunk_id>`）→ `python3 extract_run.py --prio 4` → `python3 tag_surprise.py && python3 stock.py build`。
- `stock.py build` は ネタID を `data/id_map.json` で固定するので、再実行してもIDは変わらない。

## 注意
- 数字・体験・人名の創作は禁止。カードの `使える事実・数字・プロンプト` と thinking_core にあるものだけ。製品名は「Gemini Notebook」、「Gemini Spark」とは書かない（Geminiのタスク機能）。
- 書籍・Brainの仕様・モデル名・日付は出典時点のもの。`要確認` 列に「いつ時点か」が出る。
