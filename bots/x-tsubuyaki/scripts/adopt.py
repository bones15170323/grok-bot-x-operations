#!/usr/bin/env python3
"""候補タブの「採用／不採用」を反映する。
  python3 adopt.py --date 2026-11-29
      その日の候補で、採用=「採用」の行を投稿済みへ追加し、
      採用=「不採用」の行はネタ在庫の不採用回数を増やして選ばれにくくする。
  python3 adopt.py --date 2026-11-29 --nos 2,3,5,7,9
      番号指定で採用する（互換。該当行の採用を「採用」にしてから同じ処理）。
  python3 adopt.py --date 2026-11-29 --from-sheet 候補tab.csv
      シートから書き出したCSVの採用・理由をローカルへ取り込み、同じ処理をする。
投稿URL・インプ・いいねは投稿後にシートへ記入。Xへの投稿はしない。
"""
import argparse, json, collections
from xlib import *
import stock

EVENTS = D/'rejected_events.jsonl'

def load_events():
    out = set()
    if not EVENTS.exists(): return out
    for line in EVENTS.read_text(encoding='utf-8').splitlines():
        if not line.strip(): continue
        ev = json.loads(line)
        out.add((ev.get('作成日',''), str(ev.get('番号',''))))
    return out

def already_posted(c, posted):
    d = c['作成日'][:10]; nids = set(ids_of(c.get('ネタID'))); summ = (c.get('ネタ一行要約') or '')[:40]
    for p in posted:
        if (p.get('投稿日') or '')[:10] != d: continue
        if nids and nids & set(ids_of(p.get('ネタID'))): return True
        if summ and summ in (p.get('ネタ一行要約') or ''): return True
    return False

def apply_sheet(cands, sheet_path):
    sh = read_csv(sheet_path)
    idx = {(r.get('作成日','')[:10], str(r.get('番号'))): r for r in sh}
    for c in cands:
        src = idx.get((c['作成日'][:10], str(c['番号'])))
        if not src: continue
        c['採用'] = adopt_status(src.get('採用'))
        if '理由' in src: c['理由'] = src.get('理由') or c.get('理由') or ''

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', required=True)
    ap.add_argument('--nos')
    ap.add_argument('--from-sheet')
    a = ap.parse_args()
    cands = read_csv(D/'candidates.csv', CAND_COLS)
    posted = read_csv(D/'posted.csv', POSTED_COLS)
    if a.from_sheet:
        apply_sheet(cands, a.from_sheet)
    if a.nos:
        nos = {x.strip() for x in a.nos.split(',') if x.strip()}
        for c in cands:
            if c['作成日'][:10] == a.date and str(c['番号']) in nos:
                c['採用'] = '採用'
    # normalize all
    for c in cands:
        c['採用'] = adopt_status(c.get('採用'))
        c['理由'] = c.get('理由') or ''

    added = 0; rejected = 0
    events = load_events()
    stock_rows = read_csv(D/'stock.csv', STOCK_COLS)
    by_id = {r['ネタID']: r for r in stock_rows}

    for c in cands:
        if c['作成日'][:10] != a.date: continue
        st = c['採用']
        if st == '採用':
            if already_posted(c, posted):
                continue
            posted.append({'投稿日': a.date, '形式': c['形式'], '型': c['型'], 'ネタ一行要約': c['ネタ一行要約'],
                           'キーワード': c['キーワード'], '本文': c['本文'], 'メモ': '採用(候補→投稿済み)',
                           'ネタID': c['ネタID'], '書き出し番号': c['書き出し番号']})
            added += 1
        elif st == '不採用':
            key = (c['作成日'][:10], str(c['番号']))
            if key in events: continue
            for i in ids_of(c.get('ネタID')):
                if i in by_id:
                    by_id[i]['不採用回数'] = str(int(by_id[i].get('不採用回数') or 0) + 1)
            with open(EVENTS, 'a', encoding='utf-8') as f:
                f.write(json.dumps({'作成日': c['作成日'][:10], '番号': str(c['番号']), 'ネタID': c.get('ネタID') or '',
                                    '理由': c.get('理由') or '', 'ネタ一行要約': c.get('ネタ一行要約') or ''}, ensure_ascii=False) + '\n')
            events.add(key); rejected += 1

    posted.sort(key=lambda r: r['投稿日'], reverse=True)
    write_csv(D/'posted.csv', posted, POSTED_COLS)
    write_csv(D/'candidates.csv', cands, CAND_COLS)
    write_csv(D/'stock.csv', stock_rows, STOCK_COLS)
    print('adopted', added, 'rejected', rejected)

if __name__ == '__main__':
    main()
