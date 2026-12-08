"""共通ライブラリ（既存シートの列名に合わせる）: CSV入出力・類似度・サニタイズ"""
import csv, json, re, pathlib, datetime, unicodedata
R = pathlib.Path(__file__).resolve().parent.parent  # 公開版: scripts/ の1つ上（bots/x-tsubuyaki/）を作業フォルダにする
D = R/'data'
JST = datetime.timezone(datetime.timedelta(hours=9))
STOCK_COLS = ['ネタID','出典種別','出典名','出典位置','出典URL','カテゴリ','元カテゴリ','ネタ要約','使える事実・数字・プロンプト','向きそうな形式','キーワード','元の型','過去実績','クラスタ','使用回数','最終使用日','不採用回数']
CAND_COLS = ['作成日','番号','形式','型','ネタ一行要約','キーワード','本文','重複チェック結果','採用','理由','ネタID','読者が得るもの','書き出し番号','要確認']
POSTED_COLS = ['投稿日','形式','型','ネタ一行要約','キーワード','本文','投稿URL','インプ','いいね','メモ','ネタID','書き出し番号']
def now(): return datetime.datetime.now(JST)
def read_csv(p, cols=None):
    p = pathlib.Path(p)
    if not p.exists(): return []
    with open(p, encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    if cols: rows = [{c: r.get(c,'') or '' for c in cols} for r in rows]
    return rows
def write_csv(p, rows, cols):
    with open(p, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader()
        for r in rows: w.writerow({c: r.get(c,'') for c in cols})
def norm(s):
    s = unicodedata.normalize('NFKC', s or '').lower()
    s = re.sub(r'https?://\S+|t\.co/\S+', '', s)
    return re.sub(r'[\s\W_]+', '', s)
def bigrams(s):
    s = norm(s); return {s[i:i+2] for i in range(len(s)-1)}
def jaccard(a, b):
    return len(a & b)/len(a | b) if a and b else 0.0
def kw_set(s):
    return {norm(k) for k in re.split(r'[,、，/\s]+', s or '') if len(norm(k)) >= 2}
def ids_of(s):
    return [x.strip() for x in re.split(r'[,、，\s/]+', s or '') if x.strip()]
def sanitize(s):
    s = s or ''
    s = re.sub(r'Gemini Spark|\bSpark\b', 'Geminiのタスク機能', s)
    s = s.replace('旧NotebookLM', '旧@@').replace('NotebookLM', 'Gemini Notebook').replace('旧@@', '旧NotebookLM')
    return s
def load_hooks():
    p = R/'hooks_50.md'; out = []
    if not p.exists(): return out
    for line in p.read_text(encoding='utf-8').splitlines():
        m = re.match(r'\|\s*(\d+)\s*\|\s*(.+?)\s*\|\s*(.*?)\s*\|\s*$', line)
        if m and '未記入' not in m.group(2):
            out.append(dict(no=int(m.group(1)), text=m.group(2), cond=m.group(3)))
    return out
def load_core_claims():
    p = R/'thinking_core.md'; out = {}
    if not p.exists(): return out
    sec = False
    for line in p.read_text(encoding='utf-8').splitlines():
        if line.startswith('## 8'): sec = True; continue
        if sec and line.startswith('## '): break
        m = re.match(r'\s*(\d+)\.\s*(.+)', line)
        if sec and m: out[int(m.group(1))] = re.sub(r'【出典[^】]*】', '', m.group(2)).strip()
    return out

YES = {'採用','TRUE','1','✓','○','ADOPTED','true','True'}
NO = {'不採用'}
PENDING = {'選定中','FALSE','0','','false','False'}
def adopt_status(v):
    s = (v or '').strip()
    if s in YES: return '採用'
    if s in NO: return '不採用'
    return '選定中'
def is_adopted(v): return adopt_status(v) == '採用'
def is_rejected(v): return adopt_status(v) == '不採用'
