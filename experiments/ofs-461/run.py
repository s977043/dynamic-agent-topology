"""One ephemeral process per trial. Run only with an authorized local Codex login."""
import concurrent.futures
import json
import subprocess
import tempfile
import time
from pathlib import Path

def trial(row):
    uid, _, _, prompt, _ = row
    result = dict(id=uid, output=None, usage=None, session=None)
    with tempfile.TemporaryDirectory() as wd:
        start = time.monotonic()
        try:
            p = subprocess.run(['codex','exec','--ephemeral','--skip-git-repo-check',
                '-c','project_doc_max_bytes=0','-s','read-only','--json',prompt],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, cwd=wd, timeout=120)
            result['exit'] = p.returncode
            for line in p.stdout.splitlines():
                event = json.loads(line)
                if 'thread_id' in event:
                    result['session'] = event['thread_id']
                if event.get('usage'):
                    result['usage'] = event['usage']
                item = event.get('item',{})
                if item.get('type') == 'agent_message':
                    result['output'] = item['text']
                elif item.get('type'):
                    result.setdefault('items',[]).append(item['type'])
        except (ValueError, subprocess.TimeoutExpired) as exc:
            result['error'] = type(exc).__name__
        result['seconds'] = round(time.monotonic()-start,3)
    with Path('results',uid+'.json').open('x') as f:
        json.dump(result,f)

if __name__ == '__main__':
    Path('results').mkdir()
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(trial,json.load(open('frozen.json'))))
