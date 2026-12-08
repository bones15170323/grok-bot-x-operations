#!/usr/bin/env python3
"""2段目: 生成した案を「えーたんの実際のバズ投稿・ツリー見本」と比べて、薄い/AIっぽい/淡々としていれば書き直させる。
  run_daily.py から自動で呼ばれる(--no-review で省略)。単体でも使える:
  python3 review_pass.py --ideas runtime/out/ideas_20261129.json --force 1,2,3,6,7 --out runtime/out/ideas_20261129_v2.json
  --force: 指定番号は判定せず必ず書き直す(えーたんの指摘で全面やり直すとき)
判定項目: 熱量(1-5) / AIっぽさ(1-5, 5が最悪) / 深さ(1-5) → 熱量≤3, AIっぽさ≥3, 深さ≤3, または自動検査の指摘ありで REWRITE。
長文は冒頭(約700字)だけ判定し、書き直す場合も冒頭だけ差し替える（コスト節約）。ただし長文が手順列挙・■見出し型なら --full で全文をエッセイ型に書き直す。
"""
import argparse, json, re, sys
from xlib import *
import checks, stock
from claude_call import run_claude
from pathlib import Path
CACHE = R/'cache'; OUT = R/'runtime'/'out'
def rd(p): p = Path(p); return p.read_text(encoding='utf-8').strip() if p.exists() else ''
def tree_ref(card):
    m = re.search(r'ツリー№(\d+)', card.get('出典位置', '') + ' ' + card.get('出典名', ''))
    if card.get('出典種別') != 'ツリー' or not m: return ''
    f = D/'tree_txt'/f'{int(m.group(1)):02d}.txt'
    return f.read_text(encoding='utf-8')[:3600] if f.exists() else ''
def card_block(ids, stk):
    out = []
    for i in ids:
        c = stk.get(i)
        if not c: continue
        s = f"### {i} 〔{c['カテゴリ']}〕 {c['出典名']}\n- 要約: {c['ネタ要約']}\n- 使える事実・プロンプト（出典にあるもの）: {c['使える事実・数字・プロンプト']}\n"
        t = tree_ref(c)
        if t: s += f"- 元ツリー全文（深さの基準・使える事実。丸写し禁止。製品名は「Gemini Notebook」に）:\n```\n{t}\n```\n"
        out.append(s)
    return '\n'.join(out)
def cut_intro(body, limit=700):
    if len(body) <= limit: return body, len(body)
    i = body.rfind('\n\n', 0, limit)
    i = i if i > 200 else limit
    return body[:i], i
def tree_std():
    t = rd(CACHE/'tree_quality.md'); a = t.find('## 4.'); return t[a:] if a >= 0 else t
def build_prompt(ideas, force, stk, hooks, full=False, reserved_hooks=()):
    items = []; fl = {}
    for x in ideas:
        w = checks.validate(x, hooks); fl[x['number']] = w
        b = x.get('body') or ''; shown, cut = ((b, len(b)) if full or x.get('format') != '長文' else cut_intro(b))
        it = dict(number=x['number'], format=x['format'], type=x.get('type'), summary=x.get('summary'), reader_gain=x.get('reader_gain'), hook_no=x.get('hook_no'), neta_ids=x.get('neta_ids'),
                  body=shown + ('\n（…以下省略。長文は冒頭だけ判定）' if cut < len(b) else ''), auto_flags=w, must_rewrite=x['number'] in force)
        items.append(it)
    cards = '\n'.join(card_block(x.get('neta_ids') or [], stk) for x in ideas)
    hk = '\n'.join(f"{n}. {h['text']}" + (f"  ※{h['cond']}" if h['cond'] else '') for n, h in sorted(hooks.items()))
    if reserved_hooks: hk += f"\n\n（既に他の案で使っている書き出し番号 {list(reserved_hooks)} は使わない。）"
    return f"""あなたはえーたん(@ai_jitan)の投稿の**厳しい編集者**です。下の案を、えーたん本人の実際のバズ投稿・ツリー見本と見比べて採点し、基準に届かないものを書き直します。
Xへの投稿・下書き作成はしません。JSONだけを出力します。

# 採点（各1〜5）
- heat（熱量）: えーたん本人が手打ちしたような、楽しい・ワクワク・試したくなるテンションか（神・最強・ガチで・凄すぎ・爆速・はんぱない 等の熱量語、！、驚き、「試して！」）。淡々とした説明文は1〜2。
- ai_like（AIっぽさ。5が最悪）: 教科書調・体言止め連打・「〜できます」「〜が重要です」・感情の山が無い・全文が均一、なら4〜5。
- depth（深さ）: ツリー/ランキングは、実際に使える手順・プロンプト全文・出力イメージ・なぜ効くか・失敗/注意・応用と、下の「新基準」・見本。プロンプトを並べただけは1〜2。**長文はエッセイとしての深さ**（本人の体験・感情・転機、Gemini Notebookのすばらしさ、読者の仕事や人生がどう変わるか）。手順の列挙・■見出し連打・コピペ用プロンプトだけの長文は1〜2（それはツリーの役割）。
判定: heat≤3 または ai_like≥3 または depth≤3 または auto_flags に指摘（【エラー】含む）または本文（ツリー/ランキングは親）に「Gemini Notebook」が無い、または本文に「Gem」（Gemini / Gemini Notebook は除く）があれば verdict=REWRITE。must_rewrite=true は必ず REWRITE。それ以外は OK。

# 書き直しのルール（REWRITE のみ）
- 番号・形式・neta_ids は変えない。話題（ネタ）も変えない。長文の type は「体験エッセイ」にする（「手順解説」「失敗例→直し方」は使わない）。**自動検査の指摘を全部解消する**。hook_no が空/不正なら、下の50選から最も合う1つを選び、本文1行目をその型の文言で始める（〇〇は自由に埋める）。要事実確認の型は使わない。書き直す案どうしで同じ hook_no を使わない。既に他の案で使っている番号（プロンプト末尾に記載）も使わない。
- **本文（ツリー/ランキングは親ポスト）に必ず「Gemini Notebook」という語を入れる。** 「NotebookLM」だけの表記は不可。
- **本文に「Gem」は一字も使わない**（提供終了。代わりに「スキル」。「Gemini」「Gemini Notebook」は可）。在庫・元案がGem前提でもスキルへ読み替える。操作は下の「スキルへの読み替え」の事実だけ（スキル画面で「作成」、名前・説明・指示、指示文に「Gemini Notebookの『【ノート名】』を参照すること。」、チャットで「/スキル名」）。ない操作は needs_check。例: 「鬼上司Gem」→「鬼上司スキル」。
- 書き直す案どうしで同じ hook_no を使わない（各案ちがう型）。
- 文体は「文体ルール」を厳守（熱量語・感嘆・絵文字・禁止表現・ビフォーアフター例）。
- ツリー・ランキングは「新基準」を満たす。本文は `---TWEET---` で投稿を区切り、【親】【リプn】のラベルは書かない（そのまま投稿できる文面）。リプ見出しは「❶【動詞で言い切る見出し】(1/N)」。
- 数字・体験・人名・会社名を創作しない。出力イメージは「たとえばこんな形」の例示で、実績ではない。カードの事実・元ツリーにある範囲で厚くする。「Gemini Spark」と書かない。
- 長文: 指示が全文書き直し（full）のときは `body` に2000字以上の**エッセイ全文**（引き→体験→気づき・主張→Gemini Notebookだからこそ→読者への熱いメッセージ。熱量・書き出し50選・「Gemini Notebook」必須）。手順の列挙・■見出しの並べ・①②③やSTEPの連番・失敗と直し方の一覧・コピペ用プロンプトは禁止。通常は冒頭だけを `new_opening` に書く（元の冒頭部分の置き換え）。それ以外の形式は `body` に全文。

# 長文の定義（エッセイ型）
{rd(D/'rules_longform.md')}

# スキルへの読み替え（Gemは提供終了）
{rd(D/'rules_skill.md')}

# 文体ルール
{rd(CACHE/'style_rules.md')}

# 新ツリー基準・新ランキング基準・見本（バズ期ツリー実測）
{tree_std()}

# 書き出し50選
{hk}

# 参照カード（書き直しで使える事実。これ以外の事実は作らない）
{cards or '（なし）'}

# 採点・書き直し対象
{json.dumps(items, ensure_ascii=False, indent=1)}

# 出力（JSONのみ）
{{"reviews": [{{"number": 1, "heat": 4, "ai_like": 2, "depth": 4, "verdict": "OK|REWRITE", "reason": "1文（何が足りないか）"}}],
 "rewritten": [{{"number": 1, "body": "全文（長文以外）", "new_opening": "長文のみ", "hook_no": 7, "summary": "変えた場合のみ", "keywords": "変えた場合のみ", "reader_gain": "変えた場合のみ", "needs_check": "変えた場合のみ"}}]}}
reviews は渡した全案、rewritten は REWRITE の案だけ。"""
def extract(raw):
    t = raw.strip(); m = re.search(r'```(?:json)?\s*(\{.*\})\s*```', t, re.S)
    t = m.group(1) if m else t[t.find('{'): t.rfind('}') + 1]
    return json.loads(t)
def review(ideas, force=(), only_forced=False, tag='review', full=False):
    """ideas: run_daily の案リスト。戻り値: (新しい案リスト, reviews, usage)。only_forced=True なら force 以外は送らない。"""
    hooks = checks.hooks_map(); stk = {r['ネタID']: r for r in read_csv(D/'stock.csv')}; force = set(force)
    tgt = [x for x in ideas if (x['number'] in force)] if only_forced else ideas
    if not tgt: return ideas, [], None
    reserved = sorted({int(x['hook_no']) for x in ideas if x.get('hook_no') not in (None,'','null') and str(x.get('hook_no')).isdigit() and x['number'] not in force})
    prompt = build_prompt(tgt, force, stk, hooks, full=full, reserved_hooks=reserved); (R/'runtime'/'review_prompt.md').write_text(prompt, encoding='utf-8')
    raw, info = run_claude(prompt, stage=tag); o = extract(raw); rv = {r['number']: r for r in o.get('reviews', [])}; rw = {r['number']: r for r in o.get('rewritten', [])}
    new = []
    for x in ideas:
        y = dict(x); n = x['number']
        if n in rv: y['review'] = rv[n]
        if n in rw:
            r = rw[n]; old = x.get('body') or ''
            if (not full) and x.get('format') == '長文' and r.get('new_opening'):
                _, cut = cut_intro(old); y['body'] = r['new_opening'].rstrip() + '\n' + old[cut:].lstrip('\n')
            elif r.get('body'): y['body'] = r['body']
            for k in ('hook_no', 'summary', 'keywords', 'reader_gain', 'needs_check'):
                if r.get(k) not in (None, ''): y[k] = r[k]
            y['rewritten_by_review'] = True
        new.append(y)
    return new, list(rv.values()), info
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--ideas', required=True); ap.add_argument('--force', default=''); ap.add_argument('--out', required=True); ap.add_argument('--only-forced', action='store_true'); ap.add_argument('--full', action='store_true', help='長文も全文を書き直す（通常は冒頭のみ）')
    a = ap.parse_args(); ideas = json.loads(Path(a.ideas).read_text(encoding='utf-8')); force = [int(v) for v in a.force.split(',') if v.strip()]
    new, rv, info = review(ideas, force, only_forced=a.only_forced or bool(force), tag='rewrite' if force else 'review', full=a.full)
    Path(a.out).write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding='utf-8')
    for r in rv: print(r)
    hooks = checks.hooks_map()
    for x in new:
        if x.get('rewritten_by_review'): print(x['number'], x['format'], len(x['body']), '字 | 検査:', checks.validate(x, hooks))
if __name__ == '__main__': raise SystemExit(main())
