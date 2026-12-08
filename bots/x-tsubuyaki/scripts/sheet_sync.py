#!/usr/bin/env python3
"""シート反映用の差分を出す(boxのスクリプトからはSheets APIを呼べない。えーのすけ/Grok Botが Google Sheets コネクタで反映する)。
  python3 sheet_sync.py append candidates     候補タブの『次の空き行』と、書き込む values(JSON)を出す。ローカル data/candidates.csv の未同期行
  python3 sheet_sync.py append posted         投稿済みタブも同様
  python3 sheet_sync.py usage                 ネタ在庫タブで 使用回数/最終使用日 が変わった行(行番号つき)を出す
  python3 sheet_sync.py mark candidates|posted|usage   反映が済んだら実行(次回からその行は出さない)
append_rows ではなく write_range でこの『次の空き行』に書く(appendが1001行目に落ちる問題の回避)。"""
import sys, json
from xlib import *
S = D/'sync_state.json'
st = json.load(open(S)) if S.exists() else {}
cmd = sys.argv[1]; arg = sys.argv[2] if len(sys.argv) > 2 else ''
def col(n):
    s = ''
    while n: n, r = divmod(n-1, 26); s = chr(65+r) + s
    return s
if cmd == 'append':
    cols, f = (CAND_COLS, 'candidates') if arg == 'candidates' else (POSTED_COLS, 'posted')
    rows = read_csv(D/f'{f}.csv', cols); done = st.get(f, 0)
    new = rows[done:] if f == 'candidates' else None
    if f == 'posted':   # postedは新しい順に並ぶので、同期済み行数より増えた分を先頭から取る
        new = rows[:max(0, len(rows)-done)]
    start = done + 2 if f == 'candidates' else None
    print(json.dumps({'tab': '候補' if f == 'candidates' else '投稿済み', 'next_row': (done+2) if f == 'candidates' else 'ヘッダー直下に挿入(新しい順)',
        'header': cols, 'n_new': len(new), 'range': f"A{done+2}:{col(len(cols))}{done+1+len(new)}" if f == 'candidates' else '', 'values': [[r[c] for c in cols] for r in new]}, ensure_ascii=False))
elif cmd == 'usage':
    rows = read_csv(D/'stock.csv'); snap = st.get('usage', {}); out = []
    for i, r in enumerate(rows, 2):
        v = [r['使用回数'], r['最終使用日'], r.get('不採用回数') or '0']
        if snap.get(r['ネタID']) != v: out.append({'row': i, 'id': r['ネタID'], 'range': f"O{i}:Q{i}", 'values': [[int(v[0]), v[1], int(v[2])]]})
    print(json.dumps(out, ensure_ascii=False))
elif cmd == 'mark':
    if arg == 'usage': st['usage'] = {r['ネタID']: [r['使用回数'], r['最終使用日'], r.get('不採用回数') or '0'] for r in read_csv(D/'stock.csv')}
    elif arg == 'candidates': st['candidates'] = len(read_csv(D/'candidates.csv'))
    else: st['posted'] = len(read_csv(D/'posted.csv'))
    json.dump(st, open(S, 'w')); print('marked', arg)
