"""案の自動検査（validate）。結果は候補タブの「要確認」列に入る。基準の根拠は cache/tree_quality.md（バズ期ツリー実測）と cache/style_rules.md。"""
import re
from xlib import *
SEP = '---TWEET---'
HEAT = re.compile(r'神|最強|ガチ|凄|すごい|爆速|爆上げ|圧倒的|劇的|究極|革命|魔法|はんぱない|エグ|やばい|ヤバ|マジ|超|めちゃくちゃ|めっちゃ|感動|震え|衝撃|ワクワク|キタ|最高')
AI_NG = re.compile(r'ゲームチェンジャー|解き放|掘り下げ|活用|発表できることをうれしく|#\S|ではなく、|コメントで教えて|リプで教えて|することができ|が重要です|が大切です|が可能です|活用してみましょう|ではないでしょうか|いかがでしたか|に役立ちます|効果的です|参考にしてください|という点が')
OUT_RX = re.compile(r'出力イメージ|こんな(形|答え|感じ|風|ふう)|返って(き|く)|例：|たとえば|例えば|イメージ|→|すると')
WHY_RX = re.compile(r'なぜ|理由|だから|ため|ポイント|注意|コツ|効く|効き|ので|から')
PROMPT_RX = re.compile(r'——|「[^」]{50,}」')
MIN = dict(parent=(120, 320), body=220, body_prompt=350, final=250, tree_total=1800, rank_parent=(450, 1100), rank_each=70, rank_r1=500, rank_r2=200, n_posts=(6, 9))
def hooks_map():
    return {h['no']: h for h in load_hooks()}
def norm(s): return re.sub(r'[\s　]', '', s)
def hook_ok(body, h):
    first = norm(body.split(SEP)[0])[:140]
    frags = [re.sub(r'^[でをにはがのとも]+', '', norm(f).strip('。！？…、．,')) for f in h['text'].split('〇〇')]
    frags = [f for f in frags if len(f) >= 4] or [f for f in frags if len(f) >= 3] or [norm(h['text']).strip('。！？…、')]
    return any(f in first for f in frags)
def heat_count(t): return len(HEAT.findall(t))
def validate(x, hooks=None):
    f = x.get('format'); b = (x.get('body') or '').strip(); n = len(b); w = []
    hooks = hooks if hooks is not None else hooks_map()
    # --- 共通: 書き出し50選 ---
    hn = x.get('hook_no')
    if hooks:
        if hn in (None, '', 'null') or not str(hn).strip().isdigit() or int(hn) not in hooks: w.append('【エラー】書き出し番号(hook_no)が空/不正（50選のどれかを必ず使う）')
        else:
            h = hooks[int(hn)]
            if not hook_ok(b, h): w.append(f'書き出しが型{hn}「{h["text"]}」で始まっていない')
            if h['cond']: w.append(f'型{hn}は{h["cond"]}（事実に合うか確認）')
    # --- 共通: 製品名「Gemini Notebook」（親ポスト必須） ---
    parent = b.split(SEP)[0] if f in ('ツリー', 'ランキング') else b
    if 'Gemini Notebook' not in parent:
        w.append('【エラー】本文（ツリー/ランキングは親ポスト）に「Gemini Notebook」が無い')
    gem_hits = re.findall(r'(?<![A-Za-z])Gem(?!ini)', b)
    if gem_hits:
        w.append('【エラー】本文に「Gem」がある（提供終了。スキルと書く。Gemini / Gemini Notebook は可）')
    # --- 共通: 熱量・AIっぽさ ---
    need = {'短文': 2, '長文': 4, 'ツリー': 6, 'ランキング': 4}.get(f, 2); hc = heat_count(b)
    if hc < need: w.append(f'熱量語が少ない({hc}個/目安{need}以上)')
    ng = sorted(set(AI_NG.findall(b)))
    if ng: w.append('AIっぽい言い回し: ' + '・'.join(ng))
    if f == '短文' and not re.search(r'[！!？?]', b): w.append('短文に「！」「？」が無い（淡々としすぎ）')
    # --- 形式別 ---
    if f == '長文':
        if n < 1500: w.append(f'長文が{n}字（目安2,000〜3,000字に不足）')
        if n > 3500: w.append(f'長文が{n}字（長すぎ）')
        if len(re.findall(r'■', b)) >= 3:
            w.append('【警告】長文に「■」見出しが3つ以上ある（エッセイ型にする。手順の列挙はツリーの役割）')
        if len(set(re.findall(r'[①②③④⑤⑥⑦⑧⑨⑩]', b))) >= 3:
            w.append('【警告】長文に①②③などの連番がある（手順の列挙はツリーの役割）')
        if re.search(r'(?i)(?:STEP|Step|ステップ)\s*[0-9０-９①-⑩一二三四五六七八九]', b):
            w.append('【警告】長文にSTEP/ステップの連番がある（手順の列挙はツリーの役割）')
    if f == '短文' and not 80 <= n <= 260: w.append(f'短文が{n}字（140字前後が目安）')
    if f in ('ツリー', 'ランキング') and ('【親】' in b or re.search(r'【リプ\d', b)): w.append('本文に【親】【リプn】のラベルが残っている（そのまま投稿できる文面にする）')
    if f == 'ツリー':
        ps = [p.strip() for p in b.split(SEP)]; k = len(ps); lo, hi = MIN['n_posts']
        if not lo <= k <= hi: w.append(f'ツリーが{k}投稿（親＋リプ5〜8本＝{lo}〜{hi}投稿）')
        if k >= 2:
            par = ps[0]; reps = ps[1:]; fin = reps[-1]; body = reps[:-1]
            if not MIN['parent'][0] <= len(par) <= MIN['parent'][1]: w.append(f'親が{len(par)}字（{MIN["parent"][0]}〜{MIN["parent"][1]}字）')
            if '👇' not in par: w.append('親に👇が無い')
            if n < MIN['tree_total']: w.append(f'ツリー全体が{n}字（{MIN["tree_total"]}字以上）')
            short = []; noout = []; nowhy = []; promptonly = []; nobridge = []
            for i, r in enumerate(body, 1):
                has_prompt = bool(PROMPT_RX.search(r)); need_len = MIN['body_prompt'] if has_prompt else MIN['body']
                if len(r) < need_len: short.append(f'リプ{i}={len(r)}字(要{need_len})')
                if not OUT_RX.search(r): noout.append(i)
                if not WHY_RX.search(r): nowhy.append(i)
                if has_prompt and not (OUT_RX.search(r) and WHY_RX.search(r)): promptonly.append(i)
                if '👇' not in r: nobridge.append(i)
            if short: w.append('リプが短い: ' + ' '.join(short))
            if noout: w.append(f'出力イメージが無いリプ: {noout}')
            if nowhy: w.append(f'なぜ効くか/ポイントが無いリプ: {nowhy}')
            if promptonly: w.append(f'プロンプトだけのリプ: {promptonly}')
            if nobridge: w.append(f'「次は…👇」の橋渡しが無いリプ: {nobridge}')
            if len(fin) < MIN['final']: w.append(f'まとめリプが{len(fin)}字（{MIN["final"]}字以上）')
    if f == 'ランキング':
        ps = [p.strip() for p in b.split(SEP)]
        if len(ps) < 2: w.append('ランキングが1ポスト（5位→2位を親、1位をリプに分けるツリー形式にする）')
        else:
            par = ps[0]; r1 = ps[1]
            if '1位' in par.replace('衝撃の1位', '').replace('1位は', ''): w.append('親ポストで1位を明かしている可能性')
            if '衝撃の1位は' not in par: w.append('親が「衝撃の1位は…👇」で終わっていない')
            if not MIN['rank_parent'][0] <= len(par) <= MIN['rank_parent'][1]: w.append(f'ランキング親が{len(par)}字（{MIN["rank_parent"][0]}〜{MIN["rank_parent"][1]}字）')
            marks = [(m.start(), m.group(1)) for m in re.finditer(r'(?m)^\s*[【\[]?\s*([2-5２-５])\s*位', par)]
            got = {re.sub('２','2',re.sub('３','3',re.sub('４','4',re.sub('５','5',g)))) for _, g in marks}
            if got != {'2', '3', '4', '5'}: w.append(f'親に5位〜2位の見出し行が揃っていない（見つかった: {sorted(got)}）')
            else:
                bounds = [m[0] for m in marks] + [len(par)]; secs = [par[a:b_] for a, b_ in zip(bounds, bounds[1:])]
                thin = [g for (_, g), s in zip(marks, secs) if len(s.replace('衝撃の1位は…👇', '').strip()) < MIN['rank_each']]
                if thin: w.append(f'{"・".join(thin)}位が{MIN["rank_each"]}字未満（理由＋やり方まで書く）')
            if len(r1) < MIN['rank_r1']: w.append(f'1位発表リプが{len(r1)}字（{MIN["rank_r1"]}字以上）')
            if not OUT_RX.search(r1): w.append('1位リプに出力イメージが無い')
            if not WHY_RX.search(r1): w.append('1位リプに「なぜ効くか/注意」が無い')
            if len(ps) >= 3 and len(ps[2]) < MIN['rank_r2']: w.append(f'リプ2が{len(ps[2])}字（{MIN["rank_r2"]}字以上）')
        if '今日は1つだけ' not in (ps[-1] if ps else ''): w.append('最後のポストに「今日は1つだけ」が無い')
    if not (x.get('reader_gain') or '').strip(): w.append('読者が得るものが未記入')
    return w
