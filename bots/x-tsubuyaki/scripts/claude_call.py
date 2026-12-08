"""claude -p の共通呼び出し（軽量フラグ・usage記録）。~/.claude の設定は変更しない（モデルもフラグで指定）。"""
import json, pathlib, shutil, subprocess
from xlib import *
CFG = json.loads((R/'config.json').read_text(encoding='utf-8'))
SYSTEM = 'あなたはえーたん(@ai_jitan)専属のX投稿ライターです。指示どおりJSONだけを出力します。'
def run_claude(prompt, stage='main', system=SYSTEM, out_dir=None):
    out_dir = pathlib.Path(out_dir or R/'runtime'/'out'); out_dir.mkdir(parents=True, exist_ok=True)
    bin_ = CFG['claude_bin'] if pathlib.Path(CFG['claude_bin']).exists() else shutil.which('claude')
    cmd = [bin_, '-p', '--model', CFG['model'], '--system-prompt', system, '--tools', '', '--setting-sources', '', '--disable-slash-commands',
           '--strict-mcp-config', '--no-session-persistence', '--output-format', 'json']
    p = subprocess.run(cmd, input=prompt, text=True, capture_output=True, cwd=str(R), timeout=2400)
    stamp = now().strftime('%Y%m%d_%H%M%S')
    (out_dir/f'claude_{stage}_{stamp}.log').write_text(f"$ {' '.join(cmd)}\nexit={p.returncode}\n--- stdout ---\n{p.stdout}\n--- stderr ---\n{p.stderr}\n", encoding='utf-8')
    if p.returncode: raise RuntimeError(f'claude -p failed: {p.stderr[-1500:]}')
    j = json.loads(p.stdout); u = j['usage']
    tin = u['input_tokens'] + u.get('cache_creation_input_tokens', 0) + u.get('cache_read_input_tokens', 0)
    info = dict(time=now().isoformat(), stage=stage, prompt_chars=len(prompt), in_tok=tin, out_tok=u['output_tokens'], cost_usd=j.get('total_cost_usd'), model=CFG['model'])
    with open(R/'logs'/'usage.jsonl', 'a', encoding='utf-8') as f: f.write(json.dumps(info, ensure_ascii=False) + '\n')
    print('usage:', info)
    return j['result'], info
