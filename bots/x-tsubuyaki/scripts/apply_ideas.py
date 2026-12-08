#!/usr/bin/env python3
"""書き直した案(ideas JSON)の指定番号を data/candidates.csv の該当日の行へ反映する（本文・書き出し番号・読者が得るもの・要確認）。重複チェック結果・ネタIDは維持。
  python3 apply_ideas.py --date 2026-11-29 --ideas runtime/out/ideas_20261129_v2.json --numbers 1,2,3,6,7"""
import argparse, json
from pathlib import Path
from xlib import *
import checks
ap = argparse.ArgumentParser(); ap.add_argument('--date', required=True); ap.add_argument('--ideas', required=True); ap.add_argument('--numbers', required=True); a = ap.parse_args()
ideas = {x['number']: x for x in json.loads(Path(a.ideas).read_text(encoding='utf-8'))} if False else {x['number']: x for x in json.loads(open(a.ideas, encoding='utf-8').read())}
nums = {int(v) for v in a.numbers.split(',')}; rows = read_csv(D/'candidates.csv', CAND_COLS); hooks = checks.hooks_map(); n = 0
for r in rows:
    if r['作成日'][:10] == a.date and int(r['番号']) in nums:
        x = ideas[int(r['番号'])]; rv = x.get('review') or {}
        r['本文'] = x['body']; r['書き出し番号'] = str(x.get('hook_no') or ''); r['読者が得るもの'] = x.get('reader_gain') or r['読者が得るもの']
        if x.get('summary'): r['ネタ一行要約'] = x['summary']
        if x.get('keywords'): r['キーワード'] = x['keywords']
        w = checks.validate(x, hooks)
        r['要確認'] = ' '.join(filter(None, [x.get('needs_check') or '', (f"【2段目:{'書き直し' if x.get('rewritten_by_review') else 'OK'} 熱量{rv.get('heat')}/AIっぽさ{rv.get('ai_like')}/深さ{rv.get('depth')}】" + (('旧版の指摘: ' if x.get('rewritten_by_review') else '') + (rv.get('reason') or ''))) if rv else '', ('【自動検査】' + '／'.join(w)) if w else '']))
        n += 1
write_csv(D/'candidates.csv', rows, CAND_COLS); print('updated', n, 'rows')
