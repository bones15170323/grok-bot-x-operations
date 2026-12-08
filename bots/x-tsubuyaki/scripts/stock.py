#!/usr/bin/env python3
"""ネタ在庫: data/extract/*.json(claude -p が出典から切り出したカード) → data/stock.csv
  python3 stock.py build        在庫CSVを(再)生成。使用回数・最終使用日は投稿済みから再計算
  python3 stock.py stats        件数(出典別・カテゴリ別)
select_cards() は run_daily.py から使う。"""
import json, glob, re, sys, random, math, collections, datetime
from xlib import *
IDMAP = D/'id_map.json'
def load_cards():
    files = sorted(glob.glob(str(D/'extract/*.json')))
    chunks = []
    for f in files:
        d = json.load(open(f, encoding='utf-8')); chunks.append(d)
    chunks.sort(key=lambda d: (d['chunk']['prio'], d['chunk']['chunk_id']))
    return chunks
def usage_from_posted(posted, cands=None):
    cnt = collections.Counter(); last = {}
    for r in posted:
        for i in ids_of(r.get('ネタID')):
            cnt[i] += 1
            dt = (r.get('投稿日') or '')[:10]
            if dt > last.get(i, ''): last[i] = dt
    return cnt, last
def build():
    idmap = json.load(open(IDMAP)) if IDMAP.exists() else {}
    counters = collections.Counter({k: v for k, v in idmap.get('_counters', {}).items()})
    mapping = idmap.get('map', {})
    metrics = json.load(open(D/'xarticle_metrics.json')) if (D/'xarticle_metrics.json').exists() else {}
    surprise = set(json.load(open(D/'surprise_ids.json'))) if (D/'surprise_ids.json').exists() else set()
    rows = []
    for d in load_cards():
        ch = d['chunk']; cid = ch['chunk_id']
        for i, c in enumerate(d['cards']):
            key = f'{cid}#{i}'
            if key not in mapping:
                t = ch['src_type']
                if t == '書籍': counters['BK'] += 1; nid = f"BK-{counters['BK']:03d}"
                elif t == 'Brain': counters['BR'] += 1; nid = f"BR-{counters['BR']:03d}"
                elif t == 'X記事':
                    m = re.match(r'X(\d{8})', cid); counters[cid] += 1; nid = f"XA-{m.group(1) if m else cid}-{counters[cid]:02d}"
                else: counters[cid] += 1; nid = f"TR-{cid}-{counters[cid]:02d}"
                mapping[key] = nid
            nid = mapping[key]
            perf = ''
            if ch['src_type'] == 'X記事':
                m = re.search(r'status/(\d+)', ch.get('src_url',''))
                if m and m.group(1) in metrics:
                    x = metrics[m.group(1)]; perf = f"X記事 インプ{x['impression_count']:,}・保存{x['bookmark_count']:,}・いいね{x['like_count']:,}"
            elif ch['src_type'] == 'ツリー': perf = 'バズ期ツリー（インプ数値は原本になし）'
            elif ch['src_type'] == '書籍': perf = '書籍（KADOKAWA）'
            fmt = c.get('fmt') or []
            rows.append({'ネタID': nid, '出典種別': ch['src_type'], '出典名': ch['src_name'], '出典位置': c.get('loc',''), '出典URL': ch.get('src_url',''),
                'カテゴリ': '意外な活用法' if nid in surprise else sanitize(c.get('cat','その他')), '元カテゴリ': sanitize(c.get('cat','')),
                'ネタ要約': sanitize(c.get('summary','')), '使える事実・数字・プロンプト': sanitize(c.get('facts','')),
                '向きそうな形式': '/'.join(fmt) if isinstance(fmt, list) else str(fmt), 'キーワード': sanitize(c.get('kw','')),
                '元の型': sanitize(c.get('pattern','')), '過去実績': perf})
    json.dump({'map': mapping, '_counters': dict(counters)}, open(IDMAP, 'w'), ensure_ascii=False)
    # クラスタ(似たネタをまとめる)
    bg = [bigrams(r['ネタ要約'] + ' ' + r['キーワード']) for r in rows]
    parent = list(range(len(rows)))
    def find(x):
        while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for i in range(len(rows)):
        for j in range(i+1, len(rows)):
            if jaccard(bg[i], bg[j]) >= 0.4: parent[find(j)] = find(i)
    cl = {}
    for i, r in enumerate(rows):
        root = find(i); cl.setdefault(root, rows[root]['ネタID']); r['クラスタ'] = cl[root]
    posted = read_csv(D/'posted.csv')
    cnt, last = usage_from_posted(posted)
    prev = {r['ネタID']: r.get('不採用回数') or '0' for r in read_csv(D/'stock.csv')} if (D/'stock.csv').exists() else {}
    rejf = D/'rejected_events.jsonl'
    if rejf.exists():
        import json as _json
        from collections import Counter as _C
        add = _C()
        for line in rejf.read_text(encoding='utf-8').splitlines():
            if not line.strip(): continue
            ev = _json.loads(line)
            for i in ids_of(ev.get('ネタID') or ev.get('neta_ids') or ''):
                add[i] += 1
        for i, n in add.items():
            prev[i] = str(max(int(prev.get(i) or 0), n))
    for r in rows:
        r['使用回数'] = str(cnt.get(r['ネタID'], 0)); r['最終使用日'] = last.get(r['ネタID'], '')
        r['不採用回数'] = str(int(prev.get(r['ネタID']) or 0))
    write_csv(D/'stock.csv', rows, STOCK_COLS)
    print(len(rows), 'cards ->', D/'stock.csv'); stats(rows)
def stats(rows=None):
    rows = rows or read_csv(D/'stock.csv')
    print('出典別:', dict(collections.Counter(r['出典種別'] for r in rows)))
    print('カテゴリ別:', dict(collections.Counter(r['カテゴリ'] for r in rows).most_common()))
    print('クラスタ数:', len({r['クラスタ'] for r in rows}))

GN_RX = re.compile(r'Gemini Notebook|NotebookLM|ノートブック|ソースを探す|Fast Research|Deep Research|Studio|音声解説|マインドマップ|インフォグラフィック|フラッシュカード|引用元', re.I)
OTHER_RX = re.compile(r'(?<![A-Za-z])Gem(?![A-Za-z])|GPTs|ChatGPT|Claude|Genspark|Manus|Copilot|Sora')
COMBINE_RX = re.compile(r'連携|組み合わせ|組み合わせて|渡して|読み込ま|ソースに|ノートに|Gemini Notebook|NotebookLM')
def gn_usable(r):
    """Gemini Notebookに関係ないカード（Gem単体・他ツールだけ等）は、組み合わせられる場合だけ残す。書籍は本書がGemini Notebook本なので基本OK。"""
    t = ' '.join(r.get(k,'') for k in ('ネタ要約','使える事実・数字・プロンプト','キーワード','出典名','元の型'))
    if GN_RX.search(t): return True
    if r.get('出典種別') == '書籍': return True
    if OTHER_RX.search(t): return bool(COMBINE_RX.search(t))
    return False  # ツール言及もGN言及もないカードは使わない（組み合わせようが無い）

def select_cards(n=12, seed=None, quotas=None, recent_days=21, today=None):
    """未使用・最近使っていないカードを選ぶ。書籍を約4割以上（既定5/12）、使用回数の少ないもの優先。Gemini Notebookと無関係（Gem単体・他ツールだけ等）は組み合わせ可能なものだけ。"""
    rows = read_csv(D/'stock.csv')
    posted = read_csv(D/'posted.csv'); cands = read_csv(D/'candidates.csv')
    cnt, last = usage_from_posted(posted)
    today = today or now().strftime('%Y-%m-%d')
    t0 = datetime.datetime.strptime(today, '%Y-%m-%d')
    # 最近案に出たネタ(採用・不採用問わず)と、使用済みクラスタを除く
    recent_ids = set()
    for c in cands:
        try: age = (t0 - datetime.datetime.strptime((c.get('作成日') or '')[:10], '%Y-%m-%d')).days
        except Exception: age = 999
        if age <= recent_days:
            recent_ids |= set(ids_of(c.get('ネタID')))
    used_clusters = {r['クラスタ'] for r in rows if cnt.get(r['ネタID'], 0) > 0}
    recent_clusters = {r['クラスタ'] for r in rows if r['ネタID'] in recent_ids}
    PRIV = re.compile(r'吃音|あがり症|睡眠障害|うつ病|通院|病気|持病|離婚|借金')
    pool = [r for r in rows if not PRIV.search(r['ネタ要約'] + r['使える事実・数字・プロンプト']) and r['ネタID'] not in recent_ids and r['クラスタ'] not in used_clusters and r['クラスタ'] not in recent_clusters and gn_usable(r)]
    rnd = random.Random(seed or today)
    def w(r):
        x = 1.0
        m = re.search(r'インプ([\d,]+)', r['過去実績'])
        if m: x *= 1 + min(math.log10(max(int(m.group(1).replace(',', '')), 1)) - 4, 2) * 0.3
        if len(r['使える事実・数字・プロンプト']) > 60: x *= 1.3   # 中身（手順・プロンプト）があるカードを優先
        x *= 1.0 / (1 + int(r.get('使用回数') or 0))  # 使用回数が少ないものから
        x *= 1.0 / (1 + 3 * int(r.get('不採用回数') or 0))  # 不採用になったカードは選ばれにくくする
        if r['出典種別'] == '書籍': x *= 1.4
        return max(x, 0.1)
    quotas = quotas or [(None, '書籍', 5), ('意外な活用法', None, 3), (None, 'Brain', 2), (None, 'X記事', 1), (None, 'ツリー', 1)]  # 書籍を毎日約4割以上（5/12）。残りは分散
    picked = []; catcount = collections.Counter(); clusters = set()
    def take(cat, src, k):
        cand = [r for r in pool if r not in picked and r['クラスタ'] not in clusters
                and (cat is None or r['カテゴリ'] == cat) and (src is None or r['出典種別'] == src)]
        while k > 0 and cand:
            cand2 = [r for r in cand if catcount[r['カテゴリ']] < 2 or r['カテゴリ'] == '意外な活用法'] or cand
            r = rnd.choices(cand2, weights=[w(x) for x in cand2])[0]
            picked.append(r); catcount[r['カテゴリ']] += 1; clusters.add(r['クラスタ']); cand.remove(r); k -= 1
    for cat, src, k in quotas: take(cat, src, k)
    if len(picked) < n: take(None, '書籍', n - len(picked))  # 足りなければ書籍で補充（4割を下回らない）
    take(None, None, max(0, n - len(picked)))
    return picked[:n]
if __name__ == '__main__':
    {'build': build, 'stats': stats}.get(sys.argv[1] if len(sys.argv) > 1 else 'stats', stats)()
