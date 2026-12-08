#!/usr/bin/env python3
"""えーたんの毎日X投稿案10本を Claude Code(claude -p)で作り、data/candidates.csv に残す。(ネタ在庫方式 v2)

流れ: ネタ在庫(data/stock.csv)から未使用カード12枚を選別 → thinking_core.md / hooks_50.md / 判断ルール / 投稿済み要約と一緒にプロンプト化
      → claude -p → JSON → 重複チェック(dedupe.py) → data/candidates.csv と runtime/out/sheet_rows_*.json
元のソース全文は毎日は読まない。Xへの投稿・下書きはしない。~/.claude の設定は変更しない(フラグで指定)。

  python3 run_daily.py                  本番(作成日=今日)
  python3 run_daily.py --test           テスト(重複チェック結果に「テスト」と付く)
  python3 run_daily.py --date 2026-11-29
  python3 run_daily.py --skip-claude    プロンプトを作るだけ
  python3 run_daily.py --from-json F    既存のclaude出力から取り込み
"""
import argparse, json, re, subprocess, shutil, sys, datetime
from xlib import *
from pathlib import Path
import stock, dedupe, checks, review_pass
from claude_call import run_claude as _run_claude
def run_claude(prompt): return _run_claude(prompt, stage='main')[0]
RUNTIME = R/'runtime'; OUT = RUNTIME/'out'; CTX = RUNTIME/'context'; CACHE = R/'cache'
CFG = json.loads((R/'config.json').read_text(encoding='utf-8'))
def rd(p, default=''):
    p = pathlib.Path(p); return p.read_text(encoding='utf-8').strip() if p.exists() else default
def card_md(r):
    s = f"### {r['ネタID']} 〔{r['カテゴリ']}〕 {r['出典名']}（{r['出典位置']}） 形式向き:{r['向きそうな形式']}\n- 要約: {r['ネタ要約']}\n"
    if r['使える事実・数字・プロンプト']: s += f"- 使える事実・数字・プロンプト（出典にあるもの）: {r['使える事実・数字・プロンプト']}\n"
    if r['元の型']: s += f"- 元の型: {r['元の型']}\n"
    if r['過去実績'] and r['出典種別'] == 'X記事': s += f"- 過去実績: {r['過去実績']}\n"
    if re.search(r'(?<![A-Za-z])Gem(?!ini)', (r.get('ネタ要約') or '') + (r.get('使える事実・数字・プロンプト') or '') + (r.get('出典名') or '')):
        s += '（注意: 出典がGem前提でも、本文では「スキル」に読み替える。操作は「スキルへの読み替え」の事実の範囲だけ。）\n'
    t = review_pass.tree_ref(r)
    if t: s += f"- 元ツリー全文（ツリーの深さの基準。丸写し禁止。製品名は「Gemini Notebook」に）:\n```\n{t}\n```\n"
    return s
def build_prompt(date, n_cards, seed=None):
    CTX.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    posted = read_csv(D/'posted.csv', POSTED_COLS); cands = read_csv(D/'candidates.csv', CAND_COLS)
    d0 = datetime.datetime.strptime(date, '%Y-%m-%d')
    def age(s):
        try: return (d0 - datetime.datetime.strptime(s[:10], '%Y-%m-%d')).days
        except Exception: return 9999
    cards = stock.select_cards(n=n_cards, seed=seed or date, today=date)
    # 投稿済み要約: 直近60日のオリジナル(引用QT以外)
    pl = [f"- {r['投稿日'][:10]} [{r['形式']}] {r['ネタ一行要約'][:60]} ({r['ネタID'] or '-'})" for r in posted if age(r['投稿日']) <= 60 and '引用' not in r['型'] and '引用' not in r['形式']]
    prl = [f"- {c['作成日'][:10]} #{c['番号']} [{c['形式']}] {c['ネタ一行要約'][:60]} ({c['ネタID'] or '-'}){' ※採用済' if is_adopted(c.get('採用')) else (' ※不採用' if is_rejected(c.get('採用')) else '')}" for c in cands if 0 <= age(c['作成日']) <= 21 and not c['重複チェック結果'].startswith('テスト')]
    # 書き出し: 直近7日に使った番号を除く
    hooks = load_hooks(); used = set()
    for r in posted + cands:
        if age(r.get('投稿日') or r.get('作成日') or '') <= 7 and (r.get('書き出し番号') or '').strip().isdigit(): used.add(int(r['書き出し番号']))
    hk = [f"{h['no']}. {h['text']}" + (f"  ※{h['cond']}（事実に合うときだけ使う）" if h['cond'] else '') for h in hooks if h['no'] not in used]
    hooks_txt = ('\n'.join(hk) + f"\n\n（直近7日に使った番号 {sorted(used) or 'なし'} は除外済み。10案で同じ番号を使わない。各案の hook_no に番号を必ず書き、本文1行目を選んだ型の文言で始める。※印の型は事実と合うときだけ。）") if hk else '（書き出しの型50選が空です。hooks_50.md を確認。hook_no は null にする。）'
    t = rd(R/'daily_prompt.md')
    rep = {'{{TODAY}}': date, '{{GROWING_PATTERNS}}': rd(CACHE/'growing_patterns.md', '（未記入）'), '{{STYLE_RULES}}': rd(CACHE/'style_rules.md', '（未記入）'), '{{SKILL_RULES}}': rd(D/'rules_skill.md'), '{{LONGFORM_RULES}}': rd(D/'rules_longform.md'), '{{FEEDBACK_RULES}}': rd(D/'feedback_rules.md', '（まだなし）'),
           '{{JUDGMENT_RULES}}': rd(D/'rules_for_prompt.md'), '{{HOOKS}}': hooks_txt, '{{TREE_QUALITY}}': review_pass.tree_std(), '{{THINKING_CORE}}': rd(R/'thinking_core.md'),
           '{{N_CARDS}}': str(len(cards)), '{{CARDS}}': '\n'.join(card_md(r) for r in cards), '{{POSTED}}': '\n'.join(pl[:120]) or '（なし）', '{{PROPOSED}}': '\n'.join(prl) or '（なし）'}
    for k, v in rep.items(): t = t.replace(k, v)
    (RUNTIME/'prompt_filled.md').write_text(t, encoding='utf-8')
    (CTX/'cards.json').write_text(json.dumps([r['ネタID'] for r in cards], ensure_ascii=False), encoding='utf-8')
    return t, cards, posted, cands
def extract_ideas(raw):
    t = raw.strip(); m = re.search(r'```(?:json)?\s*(\{.*\})\s*```', t, re.S)
    if m: t = m.group(1)
    else: t = t[t.find('{'): t.rfind('}') + 1]
    o = json.loads(t); ideas = o.get('ideas') if isinstance(o, dict) else o
    if not isinstance(ideas, list): raise ValueError('ideas配列なし')
    return ideas
def validate(x): return checks.validate(x)
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--test', action='store_true'); ap.add_argument('--skip-claude', action='store_true')
    ap.add_argument('--from-json'); ap.add_argument('--date'); ap.add_argument('--n-cards', type=int, default=12); ap.add_argument('--seed'); ap.add_argument('--no-review', action='store_true', help='2段目(見本と比べる編集者チェック)を省略')
    a = ap.parse_args(); date = a.date or now().strftime('%Y-%m-%d')
    prompt, cards, posted, cands = build_prompt(date, a.n_cards, a.seed)
    print(f"prompt: {RUNTIME/'prompt_filled.md'} {len(prompt)}字 / cards: {[c['ネタID'] for c in cards]}")
    if a.skip_claude: return 0
    raw = Path(a.from_json).read_text(encoding='utf-8') if a.from_json else run_claude(prompt)
    ideas = extract_ideas(raw)
    if len(ideas) != 10: print(f'warning: {len(ideas)}件', file=sys.stderr)
    if not a.no_review:
        (OUT/f"ideas_{date.replace('-','')}{'_test' if a.test else ''}_stage1.json").write_text(json.dumps(ideas, ensure_ascii=False, indent=1), encoding='utf-8')
        ideas, rv, _ = review_pass.review(ideas)
        print('2段目:', [(r['number'], r.get('heat'), r.get('ai_like'), r.get('depth'), r.get('verdict')) for r in rv])
    stk = {r['ネタID']: r for r in read_csv(D/'stock.csv')}; cl = {k: v['クラスタ'] for k, v in stk.items()}
    refs = dedupe.build_refs(posted, [c for c in cands if not c['重複チェック結果'].startswith('テスト')])
    rows = []; batch = []
    for i, x in enumerate(ideas, 1):
        ids = x.get('neta_ids') or []; ids = ids if isinstance(ids, list) else ids_of(str(ids))
        summ = x.get('summary') or ''; kw = x.get('keywords') or ''
        dup = dedupe.check(ids, summ, kw, refs, cl, batch)
        seen_ids = {i for y in rows for i in ids_of(y['ネタID']) if not i.startswith('CORE')}
        if seen_ids & set(ids):
            dup = 'NG: 同日の別案と同じネタIDを使用（' + ','.join(sorted(seen_ids & set(ids))) + '）; ' + dup
        batch.append((x.get('number') or i, summ, kw))
        if a.test: dup = f'テスト（実行確認） / {dup}'
        rows.append({'作成日': date, '番号': x.get('number') or i, '形式': x.get('format') or '', '型': x.get('type') or '', 'ネタ一行要約': summ, 'キーワード': kw,
                     '本文': x.get('body') or '', '重複チェック結果': dup, '採用': '選定中', '理由': '', 'ネタID': ','.join(ids), '読者が得るもの': x.get('reader_gain') or '',
                     '書き出し番号': '' if x.get('hook_no') in (None, '', 'null') else str(x['hook_no']),
                     '要確認': ' '.join(filter(None, [x.get('needs_check') or '', (f"【2段目:{'書き直し' if x.get('rewritten_by_review') else 'OK'} 熱量{x['review'].get('heat')}/AIっぽさ{x['review'].get('ai_like')}/深さ{x['review'].get('depth')}】" + (('旧版の指摘: ' if x.get('rewritten_by_review') else '') + (x['review'].get('reason') or ''))) if x.get('review') else '', ('【自動検査】' + '／'.join(validate(x))) if validate(x) else '']))})
    allc = cands + rows; write_csv(D/'candidates.csv', allc, CAND_COLS)
    f = OUT/f"sheet_rows_{date.replace('-','')}{'_test' if a.test else ''}.json"
    f.write_text(json.dumps([[r[c] for c in CAND_COLS] for r in rows], ensure_ascii=False), encoding='utf-8')
    (OUT/f"ideas_{date.replace('-','')}{'_test' if a.test else ''}.json").write_text(json.dumps(ideas, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{len(rows)}案 -> data/candidates.csv / {f}')
    for r in rows: print(r['番号'], r['形式'], len(r['本文']), '字 |', r['ネタID'], '|', r['重複チェック結果'][:70])
    return 0
if __name__ == '__main__': raise SystemExit(main())
