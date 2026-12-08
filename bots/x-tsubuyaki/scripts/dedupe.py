"""重複チェック: ネタID一致 → クラスタ一致 → キーワード/文面の類似。結果文字列は OK / 注意 / NG で始まる。"""
from xlib import *
import datetime
TH_NG, TH_WARN = 0.60, 0.33
def build_refs(posted, proposed):
    refs = []
    for r in posted:
        refs.append(dict(kind='投稿済み', date=(r.get('投稿日') or '')[:10], ids=set(ids_of(r.get('ネタID'))),
                         bg=bigrams((r.get('ネタ一行要約') or '') + ' ' + (r.get('キーワード') or '')), kw=kw_set(r.get('キーワード')), label=(r.get('ネタ一行要約') or '')[:40]))
    for r in proposed:
        refs.append(dict(kind='案出し済み', date=(r.get('作成日') or '')[:10], ids=set(ids_of(r.get('ネタID'))),
                         bg=bigrams((r.get('ネタ一行要約') or '') + ' ' + (r.get('キーワード') or '')), kw=kw_set(r.get('キーワード')), label=(r.get('ネタ一行要約') or '')[:40]))
    return refs
def check(idea_ids, summary, keywords, refs, cluster_of=None, batch=None):
    notes = []; level = 0
    ids = set(i for i in idea_ids if i)
    for r in refs:
        hit = ids & r['ids']
        if hit:
            if r['kind'] == '投稿済み': level = max(level, 2); notes.append(f"NG: ネタID{','.join(sorted(hit))}は{r['date']}に投稿済み")
            else: level = max(level, 1); notes.append(f"注意: ネタID{','.join(sorted(hit))}は{r['date']}に案出し済み")
    if cluster_of:
        cl = {cluster_of.get(i) for i in ids if cluster_of.get(i)}
        for r in refs:
            if r['kind'] != '投稿済み': continue
            for rid in r['ids']:
                if cluster_of.get(rid) in cl and not (ids & r['ids']):
                    level = max(level, 1); notes.append(f"注意: 似たネタ{rid}を{r['date']}に投稿済み"); break
    me = bigrams(summary + ' ' + keywords); mk = kw_set(keywords)
    best = (0, None)
    for r in refs:
        s = jaccard(me, r['bg'])
        if len(mk & r['kw']) >= 3: s = max(s, 0.4)
        if s > best[0]: best = (s, r)
    if best[1] is not None:
        s, r = best
        if s >= TH_NG: level = max(level, 2); notes.append(f"NG: {r['kind']}と酷似（{s:.2f}）{r['date']}「{r['label']}」")
        elif s >= TH_WARN: level = max(level, 1); notes.append(f"注意: {r['kind']}に近い（{s:.2f}）{r['date']}「{r['label']}」")
    if batch:
        for (n, bsum, bkw) in batch:
            s = jaccard(me, bigrams(bsum + ' ' + bkw))
            if s >= TH_WARN: level = max(level, 1); notes.append(f"注意: 今日の{n}番と近い（{s:.2f}）")
    head = ['OK', '注意', 'NG'][level]
    return head if not notes else '; '.join(dict.fromkeys(notes)) if level else 'OK'
