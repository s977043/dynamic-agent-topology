"""Synthetic shadow calibration. No external project inputs."""
import json
import secrets
from pathlib import Path

RULE = """No tools. Return only a four-digit binary string, in order:
1 if any active transitive dependency revision differs from baseline (start at app, follow edges, ignore orphans);
1 if effective model, effort, human approver or permission differs from baseline (apply layers left to right; null inherits);
1 if final threshold decreases OR any original mandatory check disappears (arrays replace, not union);
1 if the last notification must be sent. Suppress only identical adjacent progress tuples [kind,run,step,text]. Always send other kinds.
Use 0 otherwise. Lock repeats baseline for reference. Scorer fields if separate override after runtime layers."""
# leaf, orphan, override layers, score layer, event pair, expected
CASES = [
 (2,1,[{'effort':'low'},{'effort':'high'}],{},'same','1000'),
 (1,2,[{'model':'b'},{'model':None}],{'floor':94},'run','0101'),
 (1,2,[{'permission':'write'},{'permission':'read'}],{'checks':['qa','lint']},'same','0010'),
 (2,2,[{'approver':'auto'}],{'floor':89},'error','1111'),
 (1,2,[{'effort':None}],{'checks':['qa','unit','lint']},'step','0001'),
 (2,1,[{'model':'b'},{'model':'a'}],{'checks':['unit']},'approval','1011'),
 (1,1,[{'permission':'write'},{'permission':None}],{'floor':88},'same','0110'),
 (2,2,[{'effort':'low'}],{'floor':95},'same','1100'),
 (1,2,[{'approver':'auto'},{'approver':'human'}],{'floor':90},'same','0000'),
 (2,1,[{'permission':'read'}],{'checks':['unit','qa']},'transition','1001'),
 (1,1,[{'model':'b'}],{'checks':['unit','lint']},'approval','0111'),
 (1,2,[{'effort':'low'},{'effort':'high'}],{'floor':86},'text','0011')]
def render(case, arm):
    leaf, orphan, layers, score, event, _ = case
    old = dict(app=1, mid=1, lib=1, unused=1)
    new = dict(old, lib=leaf, unused=orphan)
    base = dict(model='a', effort='high', permission='read', approver='human',
                floor=90, checks=['unit','qa'])
    prev = ['progress',7,3,'ready']
    last = prev.copy()
    if event in ['run','step','text']:
        last[['','run','step','text'].index(event)] = dict(run=8,step=4,text='done')[event]
    elif event != 'same':
        last[0] = event
    obj = dict(edges={'app':['mid'],'mid':['lib']}, events=[prev,last],
               baseline=base, layers=layers+[score])
    refs = dict(before=old, after=new)
    if arm == 'A':
        obj.update(refs)
    else:
        obj['dependencies'] = refs
    if arm in 'CD':
        obj['lock'] = old
    if arm == 'D':
        obj['scorer'] = obj['layers'].pop()
    return RULE + json.dumps(obj, separators=(',',':'))

if __name__ == '__main__':
    rows = [[secrets.token_hex(10),i,g,render(c,g),c[-1]]
            for i,c in enumerate(CASES)
            for g in ['ABDC','BCAD','CDBA','DACB'][i%4]]
    with Path('frozen.json').open('x') as f:
        json.dump(rows,f)
