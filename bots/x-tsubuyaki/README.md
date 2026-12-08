# Xつぶやき君

このボットの説明欄は空。毎日の投稿案10本は、下のプロンプトとルールで作っている（Grok Botが窓口になり、本文づくりはbox上のClaude Codeに任せる）。投稿はしない。

## ファイル

- `daily_prompt.md` … 毎日Claude Codeに渡すプロンプトの型。`{{...}}` は、その日のネタカードやルールで埋める
- `skill.md` … 毎日の10案を作る手順
- `pipeline_README.md` … ネタ在庫方式の仕組み（実運用の手順書）
- `hooks_50.md` … えーたん提供の書き出し50選
- `cache/style_rules.md` … 文体ルール v2 と、2026-12-02の絶対NG
- `cache/tree_quality.md` … バズ期ツリーの実測と、新ツリー・ランキング基準
- `cache/growing_patterns.md` … 伸びる型の要点
- `data/rules_longform.md` … 長文はエッセイにする、という定義
- `data/rules_skill.md` … Gemをスキルへ読み替える事実
- `data/feedback_rules.md` … 採用・不採用から要約したルール
- `data/rules_for_prompt.md` … プロンプトに差し込む判断ルール（X投稿案に関係するもの）
- `data/stock.csv` … **架空のサンプル**のネタ在庫（実データは入れていない）
- `data/posted.csv` `data/candidates.csv` … サンプル / 空
- `judgment_rules_excerpt.md` … 判断ルールの抜粋（2026-11-29に「Bot同士」のルールを現行へ置き換え済み）
- `config.json` … 公開版の設定（Claude Codeの実行ファイル名とモデル）
- `scripts/` … 毎日の生成、自動検査、2段目の書き直し、重複チェック、サンプル実行

## 入れていないもの

ネタカードの実データ、書籍・Brainの本文、`thinking_core.md`、その日の未公開の案、シートやノートへの接続情報。2段目のチェック用プロンプトは、実行のたびにその日の案と参照カードを差し込むので、実行結果のファイルは入れていない。

## 作業フォルダの前提

`scripts/xlib.py` は、`scripts/` の1つ上（このフォルダ）を作業フォルダとして `data/` `cache/` `hooks_50.md` `daily_prompt.md` `config.json` を読む。
