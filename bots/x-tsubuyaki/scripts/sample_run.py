#!/usr/bin/env python3
"""公開版のサンプル実行。外部呼び出し（claude / X / シート）はしない。
  python3 sample_run.py
やること:
  1. data/stock.csv（架空のサンプル在庫）から、その日のネタカード12枚を選ぶ（stock.select_cards）
  2. data/sample_ideas.json（架空の案2本）を自動検査する（checks.validate）
  3. 重複チェックする（dedupe.check）。案2は data/posted.csv の架空の投稿済みと同じネタIDなので NG になる
"""
import json
from xlib import *
import stock, checks, dedupe

print('== 1. カード選別 ==')
for r in stock.select_cards(12, seed='sample', today='2026-12-09'):
    print(f"  {r['ネタID']:>15} 〔{r['カテゴリ']}〕 {r['出典種別']}")

print('\n== 2. 自動検査 ==')
ideas = json.loads((D/'sample_ideas.json').read_text(encoding='utf-8'))['ideas']
for x in ideas:
    w = checks.validate(x)
    print(f"  案{x['number']}: " + ('指摘なし' if not w else ' / '.join(w) if isinstance(w, list) else str(w)))

print('\n== 3. 重複チェック ==')
posted = read_csv(D/'posted.csv', POSTED_COLS)
cands = read_csv(D/'candidates.csv', CAND_COLS)
refs = dedupe.build_refs(posted, cands)
stk = {r['ネタID']: r for r in read_csv(D/'stock.csv')}
cl = {k: v['クラスタ'] for k, v in stk.items()}
batch = []
for x in ideas:
    res = dedupe.check(x['neta_ids'], x['summary'], x['keywords'], refs, cl, batch)
    batch.append((x['number'], x['summary'], x['keywords']))
    print(f"  案{x['number']}: {res}")
