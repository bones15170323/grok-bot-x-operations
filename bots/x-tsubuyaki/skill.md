---
name: x-daily-10-drafts
description: >-
  えーたんのX毎日投稿案10本（Gemini
  Notebook×業務効率化、短文3・長文2・ツリー3・ランキング2）を作る・作り直す・採用を記録するとき。box Claude
  Codeにネタ在庫方式で依頼し、シート「候補」に入れるまで。投稿はしない。
---
# X毎日投稿案10本（ネタ在庫方式）

えーたんが1日5投稿するための候補10案を、box上のClaude Codeに作らせる手順。**Xへの投稿・下書きはしない。** `~/.claude/settings.json` は変更しない（モデルはフラグ `--model claude-opus-5-5` で渡す）。

作業フォルダ: `bots/x-tsubuyaki/`（詳細は `pipeline_README.md`。公開版の範囲は `README.md`）
シート: 「X投稿ログ」（Googleスプレッドシート。タブ: ネタ在庫／候補／投稿済み）。公開版にはローカルCSVの写し（サンプル）だけを入れている

## 考え方（クレジットを抑える）
- 書籍『AI仕事最速大全』・Brain・X記事・バズ期ツリーは**一度だけ**ネタカード（1カード＝1投稿分）に分解済み（`data/stock.csv`）。毎日は元の全文を読まない。
- 「絶対見て」5ページは `thinking_core.md`（約4,700字＋短文化できる主張29個）に圧縮済み。`core_check.py` で元ページが更新されたときだけ `core_rebuild.py` で作り直す。
- 毎日Claude Codeに渡すのは: 未使用カード12枚（書籍を約4割以上）＋thinking_core＋書き出し50選（`hooks_50.md`）＋文体ルールv2＋バズ期ツリー見本と基準＋判断ルール抜粋＋投稿済み60日・案出し済み21日の要約。

## 毎日の手順
1. `cd bots/x-tsubuyaki/scripts && ./run_daily.sh --date YYYY-MM-DD`（約3〜4分、約$1.6。`--no-review` で2段目を省くと約$1.0）。
   - 1段目: `daily_prompt.md` に上の材料を差し込み `claude -p` で10案JSON。
   - 自動検査 `checks.py`: 「Gemini Notebook」必須（ツリー・ランキングは親）、書き出し50選の使用（hook_no必須）、文字数・ツリー各リプの要素、ランキング形式、熱量語・AIっぽい表現。
   - 2段目 `review_pass.py`: 見本と比べて薄い・淡々・検査NGの案だけ書き直す。
   - 重複チェック `dedupe.py`: ネタID→クラスタ→キーワード/要約類似→同日他案。OK／注意／NG。
2. シート反映: `python3 sheet_sync.py append candidates` の range/values を Google Sheetsコネクタの `write_range`（parseInput=true、次の空き行）で候補タブへ。長文が多いときは `make_rows_xlsx.py` → xlsxアップロード → copyPaste。反映後 `sheet_sync.py mark candidates`。
3. えーたんに10案の概要（形式・ネタ・出典・要確認）を伝え、シートを渡す。締切は前日21:00 JST。
4. 採用後: 候補タブ I 列（選定中／採用／不採用）と J 列（理由）を見て `python3 adopt.py --date YYYY-MM-DD`。「採用」は投稿済みへ、「不採用」は在庫カードの不採用回数を加算。`sheet_sync.py usage` をネタ在庫の O:Q へ。理由の生テキストは毎日読ませず、`data/feedback_rules.md` の要約だけを `daily_prompt` に入れる（更新は `update_feedback.py`、週1または新規理由5件以上）。

## 特定の案だけ書き直す
`python3 review_pass.py --ideas runtime/out/ideas_YYYYMMDD.json --force 1,2 --out runtime/out/ideas_YYYYMMDD_v2.json` → `python3 apply_ideas.py --date YYYY-MM-DD --ideas <out> --numbers 1,2` → シートの該当行を差し替え。

## 品質ルール（えーたんのフィードバック。`daily_prompt.md` に反映済み）
- 薄い案は不可。驚き・感動・悩み解決・ノウハウのどれかが必須。数字や実績の羅列だけは不可。
- 全投稿に「Gemini Notebook」。書き出しは50選から必ず。熱量語（神・凄すぎ・ガチで・最強・はんぱない）を使い、AIっぽい淡々とした文は不可。
- 短文: 思想型（thinking_coreの主張）か、誰も知らない活用法をズバリ一言。
- 長文: 1,500〜3,000字のエッセイ。短文では語りきれない熱量で、本人の体験・感情・転機と Gemini Notebook のすばらしさを語る。手順の列挙・■見出し・コピペ用プロンプトはツリーの役割なので長文では使わない。
- ツリー: バズ期並みの厚さ（各リプ220字以上、場面・手順/プロンプト・出力イメージ・なぜ効くか）。
- ランキング: 親で5位→2位、「衝撃の1位は…👇」で伏せ、1位はリプ1本目。
- 数字・体験は、カードかthinking_coreにあるものだけ。

## 新しいソースを足す
新しいX記事などは `prep_sources.py` → `extract_run.py` → `tag_surprise.py && stock.py build`（README参照）。
