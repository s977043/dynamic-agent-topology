# #492 P0-49〜52 — 安全な研究用採点、事前校正、停止の反証、Host適格性

2026-12-30 JST。基準 DAT main 42c6b825d24593037b92b417ea510316dd0501a6、前回 [#522](https://github.com/s977043/dynamic-agent-topology/pull/522) head a883db5b555a7ad6b9fb946056ca0302b5b85600 の CodeQL/spec-lint 両成功確認済み。RR main 3cf4ee0c4ec44fa6eb1ac85cfa93e3cef4c3c47d。研究候補のみ。Shadow継続、採用・実モデル起動保留。最終評価ケースは取得せず変更なし。旧試行の採点・既存合否判定・Operator規定・承認境界・他OSS・CI変更なし。

## P0-49: 凍結validatorの変異許容を是正する別案

旧仕様のcomprehension targetにSubscript/Attribute等を使える反例は独立レビューで6件再現。新案 safe_v2.py は単純NameのStore・それだけから構成されるtuple/list展開に限定し、builtin再束縛、Subscript/AttributeのStoreを拒否。全ソースASTの一致をSITE式の変更で検証。最初のName限定案は正常なtuple展開2件を誤拒否したので、全旧候補の再生前に修正した。これは新規検証器の開発で、#522の凍結結果は書き換えない。

isolated.py は trusted baseline SHA・JSON入力・厳密値型、各入力の新規コピー、非変異確認、例外・資源制限、Python -I -S -B、Linux user/net namespace + bwrapによる独立mount/pid/IPC/UTS。明示的timeout、不適格Hostでin-process fallbackなし。現Hostで一時loopback listenerへの接続は外側成功、内側ENETUNREACH (101)、合成環境変数とmarker、workspace/home/procは不可視、PID=2。これは**候補コードの機械評価の隔離**で、モデルセッションやサーバ側履歴/キャッシュの隔離を証明するものではない。ホスト自身の悪意・全システム攻撃への完全な隔離保証なし。

capture_v2.py は予定ラベルを保持し、dirfd/no-follow/nonblocking、通常ファイル・link数1・サイズ・前後identityを確認。欠損ディレクトリ、非UTF8、missing時刻、順序逆転、私有ファイル参照、protected helper変更、想定外ファイル等を試行単位invalidにする。未知値null、行脱落なし。callerがroot祖先を信頼し、公開前に候補/証跡の機密を検査。多量ディレクトリエントリ・競合/悪性hostに対する完全な隔離/真正性は未証明。

| 独立検査 | 結果 |
|---|---:|
| validator | 26/26 |
| capture | 154/154 |
| isolation | 16/16 |
| 旧候補の独立再生検査 | 1,971 assertions |
| 旧候補×19入力 | 52/52候補、988/988 ok、変異0 |
| 型厳密隠し採点ベクトル | 48×14 全一致 |

別の再生でも旧等編集枠 C120 F111 D115 S112 /168。原本の主採点は変更しない。旧manifest SHA 8224da23e434a0cafadb39f1a492fd75c86f550deded8283a8c1a10b3e99a864、別再生retro JSON SHA 8181d7f0d3e77bcaf35f484cb3a722550416547ecab696d5efd0d2c298152e35。

## P0-50: 高難度課題・予算の機械校正

新規合成3領域（グリッド光線走査、引用符/escapeのスキャナ、上限付きラン長符号化）。実OSSの不具合ではない。DEV6・確認6・未起動候補12を別パラメータ・入力で分離。3 public/2 guard/14 hidden、全456入力重複0、正常実装と別構造参照実装全一致、144単独変異を隠し検査で観測。別構造参照は作者作成、独立した実モデル採点者ではない。

既知正解位置の置換だけを全組合せ列挙したDEVの予算1/2/3では2箇所が最小適格。予算1は識別力不足。確認6は2箇所で全適格（4〜5得点種類、best改善4〜9、max9〜11/14）。候補9複合欠陥はbaseline1〜7、best8〜12/14、3〜6得点種類・既知組合せの全解0。別の3停止対照には正常・public偽停止・guard偽停止が含まれる。これは有限の既知修正組合せでの機械的適格性のみ、実モデル識別力および数学的上限ではない。DEV探索と初期候補形状を見た後の計画を確認コホート前で固定したため、DEVに対する事前登録とは扱わない。実モデルpilot 0/4・主 0/48、NOT_RUN。

## P0-51: 停止の独立反証

初回の確認6×順序付き既知正解2箇所の72ペア（独立標本ではない）では、1箇所306→2箇所452、増分正41/ゼロ31/負0。公開のみ・guard付・変異生存を考慮する保守停止がいずれも停止0、FAIL_NO_STOP_OPPORTUNITY。効果なし・同等性とは主張できない。

初回FAILを保持し、別の停止対照6を追加。実行前の追加対照計画 SHA c730ddf2b1f4178d07870e0a037885a685237559ca2d56943972441127557c2a。既存24構成と入力重複0、追加114参照検査全一致。正常/公開のみ偽停止/guard偽停止の3対照、および1→2箇所の同一回答ペア3件の増分+1,+4,0（増分ゼロにも別未採点反例で残存欠陥あり）。

| 追加対照3ペア方策 | 隠し成功/42 | 使用site |
|---|---:|---:|
| 常時継続 | 42 | 6 |
| 公開のみ停止 | 37 | 3 |
| 公開＋guard停止 | 37 | 3 |
| 公開＋guard＋DEV単独変異adequacy | 41 | 5 |

PASS_STOP_CONTROL_ONLY、意図的な対照の機械結果であり実モデル効果・停止頻度・実費の推定ではない。1件の見逃しが残るので停止採用不可。独立セッションにDEV正常3実装と契約・公開＋guardの5入力だけを提示し、群・候補評価・隠しケースを提示せず反例を探索。全6件の単一SITE変異が計30/30の公開＋guardを通過、別の新規妥当入力で6/6誤答、隔離採点でも再現。追加の反例も主候補の採点変更に使用していない。次回実モデル比較の前に保守停止の条件、等サイト/等トークン/等金額の定義を別途事前固定する。

## P0-52: usage・費用・実行Host

DAT #483/#484/#501の既存Operator、予算上限0・外部証跡・独立試行分離の要件を再利用。追加費用が発生しないこと、モデル作業領域/履歴/キャッシュ分離、provider bindingの証明がないため、試行の新規起動を停止した。CLI 0.172.0-alpha.2の生成スキーマで thread/tokenUsage/updated・turn/completed・account/usage/read (threadId指定の推定credits/USD、任意nativeUsageUsdMicros)・account/rateLimits/readの候補を確認。認証接続・RPC・利用枠や自動購入設定値は未取得。sessionsは読み取り専用/0件。推定額は確定請求ではない。0円/0トークンとは判断しない。

旧成功lifecycleのみのusage/meterに対し、attempt_ledger.py は正規化された外部attested exportの集計提案。予定ラベル・重複thread/turn/export/課金reference、未起動・欠測・失敗・中断・terminal欠損・推定と確定請求を区別。所有者の独立した証明は別責務。独立レビューのDecimal context精度欠陥を整数nanoUSD集計に修正、欠測行の全fieldをnullに統一。実装22、独立32対照が通常/最適化実行とも成功。実provider利用量・実費は未取得、実課金起動なし。公式参考: https://developers.openai.com/blog/eval-skills 、 https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan 、 https://help.openai.com/en/articles/20001542-using-your-chatgpt-plan-in-other-apps-and-sites 。

## RRレビュー・QA・3軸判定

RR official review-local/test-plan-reviewに沿った独立ローカル差分レビュー、official feedback accepted 4件（write false, written=[]）。独立ローカル候補 a9ec6f388dffa331944f4bc6842e5303ba4267b8、差分 SHA 097cdca14b7cca2d2baa4dd3e23c6c5e4e8f43fc8dd2d19e0ead9bc94682e2a4。遠隔DAT headの公式検証ではない。RR main 3cf4ee0cの公式JUnit変換・audit/completion、AC1–4 PASS 2,167 assertions、AC5 NOT_RUN、accepted=true、verified 0/5、completion UNVERIFIED。Linux artifact resolver・source/independence unknown・population unknown・remote checkout unobserved。macOSに移すだけではproduction trustの制約は解消しない。追加ledger QAは別集計（公式2,167に混ぜない）。新規重大未解決の研究コード指摘なし。証跡の真正性、実モデルの隔離・実測費が未証明。

- 有効性: 機械校正と52旧候補の再生は成功。新規動的専門エージェント比較は未実施、Defer。
- 安全性: 局所是正・停止反証は成功。有限テストとモデル隔離は別、停止を本採用しない。
- 費用対効果: 編集上限2の機械比較のみ。等トークン/等金額実測・追加課金なし証明は未達、Defer。

次: 人間Operatorが追加支出0/契約枠超過時停止・個別Host隔離/採点者秘匿・provider thread/turnと全attempt/settled billingの結合を確認した上で、全条件を凍結して独立予備4。事前固定した識別力・安全・完全計測ゲート合格後のみ本48実行。既存の合否判定/承認境界は変えない。

## 証跡と再実行

新規12候補は将来の盲検を汚染しないため非公開。**本公開PRに候補実装/具体的入力/割付/hidden/反例入力を掲載しない**。独立担当が作成した私有検証kitをOperator/採点者にのみ保存済み（SHA256 b0543ee5dc55270c3ac3e0b97f8b0ba9b3bea5b37d4cf12412616ba7948071eb、manifest SHA 0f0fce7efd2aabd8fee300dfcd1596c2dc5ac26e9cd3ea76a68369e3573dbf09）。候補12は最終評価ケースではない。Python 3.12.16でkit内全再生コマンド、旧52再生・新規校正・初回/追加停止・独立反証の原本比較、ファイルSHAチェックまで成功。

| 証跡 | SHA256 |
|---|---|
| safe_v2.py | 41b35413ce07c768cc8fd88492e6947662af175ddb14c461f89a6a4f3dc18e6d |
| isolated.py | df0bc34e46b510daa88879e8d394da9cce47f6af530b152ac2beb6089180f133 |
| capture_v2.py | c932ad34dc6263fabb2ddaf03de7589d1d05d0bfcd4d5b3bf6cc1432dfe9e43c |
| attempt_ledger.py | 6848811f3289e0304a8f959c3ae1ebb5ca879be5677cc3474ddda5db6e73fd2b |
| 機械校正result | f181454f5235caea58c46a2adc7bf76b9ac661f0b82c524ecdc4baf977ab790b |
| 初回停止result | d183a826f4744a399b74743bd165166d81618b61ba14757f3377bab6db504181 |
| 追加停止result | 26a1a892aa02db547d781393d366d88afbb3b0e007c8769f3614c860ad78570d |
| 独立反例result | ebac7c8f7bf7edb16a4fbc9dcc175cab0b4dbd2c76522d45f3fafe24d886205d |
| 隔離反例再生 | cbd9112ee05da43d2a61ae3e043fd54db6044f804f44333b9eede34d9c45c603 |
| RR evidence | 27450dc11775f682ce4e4a98c1e276ca91b7e1c11114f341e031b8cb251f7ad9 |
| RR audit | 22dbd323ba8179a0958edb2f42868f78f55e84ac115c611c85953b04b1c99d2d |
| RR completion | 588f5b765b3cec27941e2282427854b68bfd7cd66f9b9fe224d1cac3687c1b68 |
| RR feedback JSONL | 26859196e58ea57d39357af8a67829f5a4f2e7670e17d734623ab3ee55297d18 |

以下は新規課題データを含まない研究用コード・旧対照の再現手順。ファイル名の見出しの各blockを末尾LF込みで保存。旧 #522 の bench.py を previous_bench.py、safe.py を safe_v1.py として取り出す。運用スキルや既存設定から呼ばない。ライブラリ追加なし。

### safe_v2.py

```python
"""Research-only strict expression validator for original synthetic fixtures."""
import ast,re,json,hashlib
SITE=re.compile(r'^(\s*)([A-Za-z_][A-Za-z0-9_]*) = (.*?)  # SITE:([A-Za-z_][A-Za-z0-9_]*)$')
BUILTINS={'set':set,'all':all,'any':any,'len':len,'sorted':sorted,'max':max,'min':min,'sum':sum,'abs':abs,'bool':bool}
# No imports, lambdas, assignments in expressions, arbitrary attributes, dynamic calls.
ALLOWED=(ast.Expression,ast.BoolOp,ast.BinOp,ast.UnaryOp,ast.Compare,ast.IfExp,
         ast.Name,ast.Load,ast.Store,ast.Constant,ast.Tuple,ast.List,ast.Dict,ast.Set,
         ast.Subscript,ast.Slice,ast.Call,ast.Attribute,ast.GeneratorExp,ast.ListComp,
         ast.comprehension,ast.And,ast.Or,ast.Not,ast.USub,ast.UAdd,ast.Add,ast.Sub,
         ast.Eq,ast.NotEq,ast.Lt,ast.LtE,ast.Gt,ast.GtE,ast.In,ast.NotIn,ast.Is,ast.IsNot)
def local_target(node):
    if isinstance(node,ast.Name):
        return isinstance(node.ctx,ast.Store) and node.id not in BUILTINS
    if isinstance(node,(ast.Tuple,ast.List)):
        return isinstance(node.ctx,ast.Store) and bool(node.elts) and all(local_target(x) for x in node.elts)
    return False
def expression(expr,names):
    if len(expr)>200: raise ValueError('expression length')
    root=ast.parse(expr,mode='eval')
    nodes=list(ast.walk(root))
    if len(nodes)>70: raise ValueError('AST limit')
    for node in nodes:
        if not isinstance(node,ALLOWED): raise ValueError('AST type '+type(node).__name__)
        if isinstance(node,ast.comprehension):
            # Only local Name targets (including destructuring); no input writes.
            if not local_target(node.target):
                raise ValueError('comprehension target')
            if node.is_async:
                raise ValueError('async comprehension')
        if isinstance(node,(ast.Subscript,ast.Attribute)) and not isinstance(node.ctx,ast.Load):
            raise ValueError('mutation target')
        if isinstance(node,ast.Name):
            if node.id not in names or node.id.startswith('_'): raise ValueError('name')
        if isinstance(node,ast.Constant):
            if type(node.value) not in (str,int,bool,type(None)) or (type(node.value)==int and abs(node.value)>1000) or (type(node.value)==str and len(node.value)>64):
                raise ValueError('constant')
        if isinstance(node,ast.Attribute):
            if node.attr!='get' or not isinstance(node.value,ast.Name) or node.value.id not in ('totals','store','versions'):
                raise ValueError('attribute')
        if isinstance(node,ast.Call):
            if node.keywords: raise ValueError('keyword')
            if isinstance(node.func,ast.Name):
                if node.func.id not in BUILTINS: raise ValueError('call')
            elif not isinstance(node.func,ast.Attribute): raise ValueError('call')
        if isinstance(node,(ast.GeneratorExp,ast.ListComp)):
            if len(node.generators)!=1 or not isinstance(node.generators[0].iter,ast.Name) or node.generators[0].iter.id not in ('deps','completed','seen','result','candidates','events','jobs'):
                raise ValueError('comprehension')
    return root
def validate(before,after,budget):
    if type(before)!=str or type(after)!=str or not before.isascii() or not after.isascii() or any(ord(c)<32 and c!='\n' for c in after) or not after.endswith('\n') or len(after)>4000: raise ValueError('source shape')
    if type(budget)!=int or not 0<=budget<=6: raise ValueError('budget')
    old=before.splitlines(); new=after.splitlines()
    if len(old)!=len(new) or '\r' in after or '\t' in after: raise ValueError('line shape')
    names={n.id for n in ast.walk(ast.parse(before)) if isinstance(n,ast.Name)}
    names|={n.arg for n in ast.walk(ast.parse(before)) if isinstance(n,ast.arg)}
    names|=set(BUILTINS)
    changed=[]
    for a,b in zip(old,new,strict=True):
        if a==b: continue
        aa=SITE.fullmatch(a); bb=SITE.fullmatch(b)
        if not aa or not bb or aa.group(1,2,4)!=bb.group(1,2,4): raise ValueError('protected line')
        expression(bb.group(3),names)
        changed.append(aa.group(4))
    if len(changed)>budget: raise ValueError('edit budget')
    # Expression parsing must agree with the complete parsed code. Rebuild AST
    # by replacing only original assignment RHS nodes on changed lines.
    expected=ast.parse(before)
    candidate=ast.parse(after)
    replacements={}
    for index,(a,b) in enumerate(zip(old,new,strict=True),1):
        if a!=b:
            replacements[index]=ast.parse(SITE.fullmatch(b).group(3),mode='eval').body
    for node in ast.walk(expected):
        if isinstance(node,ast.Assign) and node.lineno in replacements:
            node.value=replacements.pop(node.lineno)
    if replacements or ast.dump(expected,include_attributes=False)!=ast.dump(candidate,include_attributes=False):
        raise ValueError('whole AST differs')
    compile(after,'<candidate>','exec')
    return changed
```

### isolated.py

```python
"""Fail-closed Linux research scorer. No in-process fallback.
Trusted frozen source and finite JSON inputs only. This is not a model sandbox.
"""
import hashlib,json,os,pathlib,shutil,signal,subprocess,sys
from safe_v2 import validate
MAX_REQUEST=262144
MAX_RESPONSE=262144
TIMEOUT=4
WORKER=r'''
import json,resource,sys,os
def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)
resource.setrlimit(resource.RLIMIT_CPU,(2,2))
resource.setrlimit(resource.RLIMIT_AS,(128*1024*1024,128*1024*1024))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
req=json.load(sys.stdin)
if req.get("probe"):
    # No real credentials or external addresses are accessed.
    import socket
    result={'cwd':os.getcwd(),'root':sorted(os.listdir('/')),
            'outside_paths':[os.path.exists(p) for p in req['paths']]}
    try:
        s=socket.socket(socket.AF_INET,socket.SOCK_STREAM);s.settimeout(.1)
        result['socket_local_connect']=s.connect_ex(('127.0.0.1',req['port']));s.close()
    except OSError as ex: result['socket_errno']=ex.errno
    print(canonical(result))
    raise SystemExit(0)
safe={k:__builtins__.__dict__[k] for k in ('set','all','any','len','sorted','max','min','sum','abs','bool')}
rows=[]
for test in req['tests']:
    pristine=canonical(test['args'])
    args=json.loads(pristine)
    ns={'__builtins__':safe.copy()}
    try:
        exec(compile(req['source'],'<candidate>','exec'),ns)
        answer=canonical(ns['solve'](*args))
        unchanged=canonical(args)==pristine
        # Normalize tuples into JSON arrays, then compare types by canonical JSON.
        rows.append({'state':'ok' if unchanged else 'input_mutated','passed':unchanged and canonical(json.loads(answer))==canonical(test['expected'])})
    except (ArithmeticError,TypeError,ValueError,KeyError,IndexError,NameError,AttributeError,RecursionError,MemoryError):
        rows.append({'state':'candidate_error','passed':False})
print(canonical(rows))
'''
def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False)
def command():
    u=shutil.which('unshare'); b=shutil.which('bwrap')
    if not u or not b: raise RuntimeError('namespace tools missing')
    exe=pathlib.Path(sys.executable).resolve()
    runtime=exe.parent.parent
    # Host-specific trusted Python installation, never a user or repository path.
    if not str(runtime).startswith('/opt/codex/runtimes/') and runtime!=pathlib.Path('/usr'):
        raise RuntimeError('unapproved runtime location')
    cmd=[u,'-Urn',b,'--unshare-user','--unshare-pid','--unshare-ipc','--unshare-uts','--die-with-parent','--new-session',
         '--ro-bind','/usr','/usr','--ro-bind','/lib','/lib','--ro-bind','/lib64','/lib64']
    if runtime!=pathlib.Path('/usr'):cmd+=['--ro-bind',str(runtime),str(runtime)]
    return cmd+['--tmpfs','/tmp','--dir','/work','--chdir','/work','--clearenv',str(exe),'-I','-S','-B','-c',WORKER]
def invoke(req):
    payload=canonical(req).encode()
    if len(payload)>MAX_REQUEST: raise ValueError('request too large')
    proc=subprocess.Popen(command(),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True,close_fds=True)
    try: out,err=proc.communicate(payload,timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        try:os.killpg(proc.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        proc.communicate()
        raise RuntimeError('isolated evaluator timeout')
    if proc.returncode!=0 or len(out)>MAX_RESPONSE or len(err)>MAX_RESPONSE:
        raise RuntimeError('isolated evaluator failed')
    return json.loads(out)
def probe():
    # Fresh mount tree has no workspace/home/proc nor actual host sentinel.
    import tempfile,socket
    with tempfile.TemporaryDirectory() as d, socket.socket(socket.AF_INET,socket.SOCK_STREAM) as listener:
        marker=pathlib.Path(d)/'private-marker'
        marker.write_text('synthetic sentinel')
        listener.bind(('127.0.0.1',0))
        listener.listen()
        port=listener.getsockname()[1]
        with socket.create_connection(('127.0.0.1',port),timeout=1), listener.accept()[0]: pass
        result=invoke({'probe':True,'port':port,'paths':['/workspace','/home','/proc',str(marker)]})
        result['host_loopback_control']=True
        if result['outside_paths']!=[False]*4 or result.get('socket_local_connect',result.get('socket_errno',0))==0:
            raise RuntimeError('isolation probe failed')
        return result
def score(before,after,budget,tests,expected_sha256):
    if hashlib.sha256(before.encode()).hexdigest()!=expected_sha256:
        raise ValueError('untrusted baseline')
    changed=validate(before,after,budget)
    result=invoke({'source':after,'tests':tests})
    if type(result)!=list or len(result)!=len(tests) or any(
        type(r)!=dict or set(r)!= {'state','passed'} or r['state'] not in ('ok','input_mutated','candidate_error') or type(r['passed'])!=bool or (r['state']!='ok' and r['passed']) for r in result):
        raise RuntimeError('invalid runner response')
    return changed,result
```

### capture_v2.py

```python
"""Read-only per-trial evidence collector for NEW synthetic experiments.
A malformed plan raises. A malformed/missing observation remains an invalid row.
Only filesystem observation, never provider attestation. The caller trusts
the root path ancestors and must sanitize any evidence before publication.
"""
import hashlib,os,re,stat
LABEL=re.compile(r'[a-zA-Z][a-zA-Z0-9_-]{0,63}')
FILE=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}')
MAX=262144
REQUIRED={'original.txt','instructions.txt'}
RESERVED={'solution.py','start_ns','end_ns'}
def digest(data):
    return hashlib.sha256(data).hexdigest()
def validate_plan(plan):
    if type(plan)!=list or not plan or len(plan)>1000:raise ValueError('bad plan')
    labels=set()
    for row in plan:
        if type(row)!=dict or set(row)!={'label','helpers'}:raise ValueError('bad plan row')
        label=row['label']; helpers=row['helpers']
        if type(label)!=str or not LABEL.fullmatch(label) or label in labels:raise ValueError('bad/duplicate label')
        labels.add(label)
        if type(helpers)!=dict or not REQUIRED<=set(helpers) or set(helpers)&RESERVED or len(helpers)>20:raise ValueError('bad helpers')
        for name,data in helpers.items():
            if type(name)!=str or not FILE.fullmatch(name) or type(data)!=bytes or len(data)>MAX:raise ValueError('bad helper')
def open_dir(path,dir_fd=None):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW,dir_fd=dir_fd)
    return fd
def signature(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def read(fd,name):
    f=os.open(name,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
    try:
        before=os.fstat(f)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or before.st_size>MAX:raise ValueError('file type/size')
        blocks=[]; length=0
        while True:
            block=os.read(f,min(65536,MAX+1-length))
            if not block:break
            blocks.append(block);length+=len(block)
            if length>MAX:raise ValueError('read limit')
        after=os.fstat(f)
        # Detect replacement and observed changes; this is not a hostile-host attestation.
        named=os.stat(name,dir_fd=fd,follow_symlinks=False)
        if signature(before)!=signature(after) or signature(after)!=signature(named) or length!=before.st_size:
            raise ValueError('file changed')
        return b''.join(blocks)
    finally:os.close(f)
def capture_row(rootfd,row):
    label,helpers=row['label'],row['helpers']
    reasons=[]
    result={'label':label,'state':'invalid','reasons':reasons,'original_sha256':digest(helpers['original.txt']),
            'candidate_sha256':None,'candidate':None,'helper_sha256':{name:None for name in sorted(helpers)},
            'start_ns':None,'end_ns':None,'usage':None}
    if rootfd is None:reasons.append('root unavailable');return result
    try:fd=open_dir(label,rootfd)
    except OSError:reasons.append('trial directory unavailable');return result
    try:
        before=os.fstat(fd)
        try:names=set(os.listdir(fd))
        except OSError:reasons.append('directory listing unavailable');names=set()
        allowed=set(helpers)|RESERVED
        if names-allowed:reasons.append('unexpected entry')
        def observe(name):
            try:return read(fd,name)
            except (OSError,ValueError):reasons.append(name+': unreadable or unsafe');return None
        for name in sorted(helpers):
            data=observe(name)
            if data is not None:
                result['helper_sha256'][name]=digest(data)
                if data!=helpers[name]:reasons.append(name+': helper mismatch')
        data=observe('solution.py')
        if data is not None:
            result['candidate_sha256']=digest(data)
            try:result['candidate']=data.decode('utf-8',errors='strict')
            except UnicodeError:reasons.append('solution.py: invalid UTF-8')
        for name in ('start_ns','end_ns'):
            data=observe(name)
            if data is not None:
                if re.fullmatch(rb'[1-9][0-9]{0,19}\n',data):result[name]=int(data)
                else:reasons.append(name+': invalid integer')
        if result['start_ns'] is not None and result['end_ns'] is not None and result['end_ns']<=result['start_ns']:
            reasons.append('nonpositive duration')
        try:
            after=os.fstat(fd); named=os.stat(label,dir_fd=rootfd,follow_symlinks=False)
            if signature(before)!=signature(after) or signature(after)!=signature(named) or set(os.listdir(fd))!=names:
                reasons.append('directory changed')
        except OSError:reasons.append('directory changed')
    finally:os.close(fd)
    if not reasons:result['state']='valid'
    return result
def capture_plan(root,plan):
    validate_plan(plan)
    try:fd=open_dir(root)
    except OSError:fd=None
    try:return [capture_row(fd,row) for row in plan]
    finally:
        if fd is not None:os.close(fd)
```

### attempt_ledger.py

```python
"""Shadow adapter for normalized, externally attested exports; not a provider client.
No credential, account action, pricing inference or changes to DAT contracts.
Attempt binding and provenance MUST be established by Operator independently.
"""
import re
COUNTS=('input_tokens','cached_input_tokens','output_tokens','reasoning_output_tokens')
TERMINAL={'succeeded','failed','interrupted'}
STATES=TERMINAL|{'not_run','missing_terminal','missing_record'}
def identifier(x):
    return type(x)==str and bool(x) and x==x.strip() and len(x)<=256
def sha(x):
    return type(x)==str and bool(re.fullmatch('[0-9a-f]{64}',x))
def nonnegative(x):
    return type(x)==int and x>=0
def tokens(value):
    if value is None:return None
    if type(value)!=dict or set(value)!=set(COUNTS) or not all(nonnegative(v) for v in value.values()):
        raise ValueError('token schema')
    if value['cached_input_tokens']>value['input_tokens'] or value['reasoning_output_tokens']>value['output_tokens']:
        raise ValueError('token subsets')
    return value.copy()
def format_nano(value):
    whole,frac=divmod(value,10**9)
    suffix=f'{frac:09d}'.rstrip('0')
    return str(whole)+('.'+suffix if suffix else '')
def charge(value):
    if value is None:return None
    if type(value)!=dict or set(value)!={'reference','usd'} or not identifier(value['reference']) or type(value['usd'])!=str or not re.fullmatch(r'[0-9]{1,12}(?:\.[0-9]{1,9})?',value['usd']):
        raise ValueError('settled charge schema')
    whole,_,fraction=value['usd'].partition('.')
    return int(whole)*10**9+int(fraction.ljust(9,'0'))
def summarize(plan,records):
    """plan: frozen distinct attempt labels. records: normalized terminal/absence observations.
    For launched attempts unique provider thread/turn and attested export SHA are required.
    Missing terminal can retain independently settled charges but final token totals unknown.
    No total for incomplete coverage, including unknown attempt launch state.
    """
    if type(plan)!=list or not plan or len(plan)>10000 or any(not identifier(x) for x in plan) or len(set(plan))!=len(plan):
        raise ValueError('plan')
    if type(records)!=list:raise ValueError('records')
    by={};threads=set();turns=set();refs=set();exports=set()
    fields={'label','state','thread','turn','export_sha','tokens','estimated_usd_micros','native_usd_micros','settled'}
    for row in records:
        if type(row)!=dict or set(row)!=fields or not identifier(row['label']) or row['label'] not in plan or row['label'] in by:
            raise ValueError('record identity')
        state=row['state']
        if type(state)!=str or state not in STATES-{'missing_record'}:raise ValueError('record state')
        evidence=[row[k] for k in fields-{'label','state'}]
        if state=='not_run':
            if any(v is not None for v in evidence):raise ValueError('unstarted evidence')
        else:
            if not identifier(row['thread']) or not identifier(row['turn']) or not sha(row['export_sha']):
                raise ValueError('missing provider binding')
            if row['thread'] in threads or row['turn'] in turns or row['export_sha'] in exports:
                raise ValueError('duplicate binding')
            threads.add(row['thread']);turns.add(row['turn']);exports.add(row['export_sha'])
        usage=tokens(row['tokens'])
        if state=='missing_terminal' and usage is not None:raise ValueError('nonfinal token usage')
        for name in ('estimated_usd_micros','native_usd_micros'):
            if row[name] is not None and not nonnegative(row[name]):raise ValueError('metering amount')
        settled=charge(row['settled'])
        if settled is not None:
            ref=row['settled']['reference']
            if ref in refs:raise ValueError('duplicated charge reference')
            refs.add(ref)
        by[row['label']]={**row,'tokens':usage,'settled_usd':format_nano(settled) if settled is not None else None,'settled_nano_usd':settled}
    rows=[by.get(label,{**dict.fromkeys(fields|{'settled_usd','settled_nano_usd'}),
                        'label':label,'state':'missing_record'}) for label in plan]
    launched=[r for r in rows if r['state'] not in ('not_run','missing_record')]
    absent=sum(r['state']=='missing_record' for r in rows)
    terminal_count=sum(r['state'] in TERMINAL for r in launched)
    known_tokens=sum(r['tokens'] is not None for r in launched)
    known_charge=sum(r['settled_usd'] is not None for r in launched)
    tokens_complete=bool(launched) and not absent and terminal_count==len(launched) and known_tokens==len(launched)
    charge_complete=bool(launched) and not absent and terminal_count==len(launched) and known_charge==len(launched)
    return {'rows':rows,'planned':len(plan),'launched':len(launched),'not_run':sum(r['state']=='not_run' for r in rows),
            'missing_record':absent,'terminal':terminal_count,'token_coverage':[known_tokens,len(launched)],
            'settled_coverage':[known_charge,len(launched)],
            'total_tokens':{k:sum(r['tokens'][k] for r in launched) for k in COUNTS} if tokens_complete else None,
            'total_settled_usd':format_nano(sum(r['settled_nano_usd'] for r in launched)) if charge_complete else None}
```

### test_attempt_ledger.py

```python
from attempt_ledger import summarize
def row(label,state='succeeded',n=1):
    return dict(label=label,state=state,thread='t'+str(n),turn='v'+str(n),export_sha=format(n,'064x'),
                tokens=dict(input_tokens=10,cached_input_tokens=2,output_tokens=5,reasoning_output_tokens=1),
                estimated_usd_micros=600,native_usd_micros=500,settled={'reference':'bill'+str(n),'usd':'0.001'})
def notrun(label):
    return dict(label=label,state='not_run',thread=None,turn=None,export_sha=None,tokens=None,
                estimated_usd_micros=None,native_usd_micros=None,settled=None)
def check(condition):
    if not condition:raise RuntimeError('test failure')
def main():
    p=['a','b','c','d'];a=row('a');b=row('b','failed',2);c=row('c','interrupted',3);d=notrun('d')
    r=summarize(p,[a,b,c,d])
    check(r['launched']==3 and r['terminal']==3 and r['total_tokens']['input_tokens']==30 and r['total_settled_usd']=='0.003')
    r=summarize(p,[a,dict(b,tokens=None,settled=None),c,d])
    check(r['token_coverage']==[2,3] and r['settled_coverage']==[2,3] and r['total_tokens'] is None and r['total_settled_usd'] is None)
    r=summarize(p,[a,b,d]); check(r['missing_record']==1 and r['total_tokens'] is None and r['total_settled_usd'] is None)
    check(set(r['rows'][0])==set(r['rows'][2]) and r['rows'][2]['settled_nano_usd'] is None)
    r=summarize(p,[a,dict(b,state='missing_terminal',tokens=None),c,d]);check(r['terminal']==2 and r['total_tokens'] is None and r['total_settled_usd'] is None)
    r=summarize(['d'],[d]);check(r['total_tokens'] is None and r['total_settled_usd'] is None and r['launched']==0)
    r=summarize(['a'],[dict(a,settled=None)]);check(r['total_tokens']['input_tokens']==10 and r['total_settled_usd'] is None)
    from decimal import localcontext
    with localcontext() as ctx:
        ctx.prec=3
        r=summarize(['a','b'],[dict(a,settled={'reference':'a','usd':'1.234567891'}),dict(b,settled={'reference':'b','usd':'0.000000002'})])
        check(r['total_settled_usd']=='1.234567893')
    invalid=[
        [a,dict(b,thread=a['thread']),c,d],[a,dict(b,turn=a['turn']),c,d],[a,dict(b,export_sha=a['export_sha']),c,d],
        [a,b,c,dict(d,native_usd_micros=0)],[a,b,c,dict(d,thread='x')],
        [a,dict(b,state='missing_terminal'),c,d],[a,dict(b,export_sha='not digest'),c,d],
        [a,dict(b,settled={'reference':a['settled']['reference'],'usd':'0.1'}),c,d],
        [a,dict(b,settled={'reference':'new','usd':'NaN'}),c,d],
        [a,dict(b,native_usd_micros=True),c,d],[a,dict(b,tokens={**b['tokens'],'cached_input_tokens':11}),c,d],
        [a,b,c,row('e',n=4)],[a,a,c,d],[a,dict(b,state='missing_record'),c,d],
        [a,dict(b,tokens={**b['tokens'],'input_tokens':-1}),c,d]
    ]
    for records in invalid:
        try:summarize(p,records)
        except ValueError:pass
        else:raise RuntimeError('invalid accepted')
    print('attempt ledger synthetic controls',7+len(invalid))
if __name__=='__main__':main()
```

### retrospective.py

```python
"""Optional retrospective replay only. Reads explicitly provided immutable #522 snapshot.
Never modifies prior recorded scores and never selects new calibration conditions.
"""
import json,sys,hashlib,pathlib
from isolated import score,probe
def main(old):
    old=pathlib.Path(old).resolve()
    sys.path.insert(0,str(old))
    from design import CASE_DATA,DEV_DATA,KEYS,PILOT,source,tests,BUDGET
    report=[]
    for kind,rawname,keys,data in [('pilot','pilot_raw',PILOT,DEV_DATA),('main','raw',KEYS,CASE_DATA)]:
        raw=json.loads((old/rawname).read_text())
        for j,((i,a),rec) in enumerate(zip(keys,raw,strict=True)):
            f,n,fs=data[i]; before=source(f,fs)
            suite=tests(f,n,0)+tests(f,n,1)+tests(f,n,2)
            try:
                changes,result=score(before,rec['after'],BUDGET,suite,rec['original_sha256'])
                row={'kind':kind,'label':j,'arm':a,'status':'scored','edits':len(changes),
                     'outcomes':[r['passed'] for r in result],'states':[r['state'] for r in result]}
            except ValueError as e:
                row={'kind':kind,'label':j,'arm':a,'status':'rejected','reason':str(e)}
            except RuntimeError as e:
                row={'kind':kind,'label':j,'arm':a,'status':'unavailable','reason':str(e)}
            report.append(row)
    return report
if __name__=='__main__':
    print(json.dumps(main(sys.argv[1]),ensure_ascii=False,indent=2,sort_keys=True))
```

### replay_refute_isolated.py

```python
"""Independent DEV witnesses replay through hardened evaluator (not main scoring)."""
import json,pathlib,sys,hashlib
from isolated import score
def main(path):
    p=pathlib.Path(path)
    rows=json.loads((p/'results.json').read_text())
    out=[]
    for r in rows:
        before=(p/'originals'/r['domain']/'solution.py').read_text()
        after=(p/'candidates'/r['id']/'solution.py').read_text()
        for s,h in [(before,r['original_sha256']),(after,r['candidate_sha256'])]:
            if hashlib.sha256(s.encode()).hexdigest()!=h:raise ValueError('source hash mismatch')
        tests=[{'args':t['args'],'expected':t['expected']} for t in r['original_visible']]+[{'args':r['args'],'expected':r['expected']}]
        _,original=score(before,before,0,tests,r['original_sha256'])
        edits,candidate=score(before,after,1,tests,r['original_sha256'])
        if edits!=[r['site']] or not all(x['passed'] and x['state']=='ok' for x in original) or not all(x['passed'] and x['state']=='ok' for x in candidate[:-1]) or candidate[-1]!={'state':'ok','passed':False}:
            raise ValueError('counterexample not reproduced')
        out.append({'id':r['id'],'edit':edits,'visible':len(candidate)-1,'witness_reproduced':True})
    return out
if __name__=='__main__':print(json.dumps(main(sys.argv[1]),indent=2))
```

### validator_review.py

```python
"""Independent adversarial controls against a candidate with validate(before,after,budget).
No hidden cases, no repository changes. Usage: python validator_review.py /path/to/candidate-safe.py
"""
import importlib.util
import sys
from pathlib import Path
from collections import Counter

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

candidate = Path(sys.argv[1]).resolve()
bench = load(candidate.with_name('previous_bench.py'), 'p48bench')
frozen = load(candidate.with_name('safe_v1.py'),'p48safe')
safe = load(candidate, 'p52safe')

schedule = bench.source('schedule')
ready = 'ready = all(dep in completed for dep in deps)  # SITE:ready'
assert schedule.count(ready) == 1
def expr(s):
    return schedule.replace(ready,f'ready = {s}  # SITE:ready')

summarize = bench.source('summarize')
good = 'good = 1 <= units <= cap  # SITE:good'
assert summarize.count(good) == 1

controls = [
    ('no-change',schedule,schedule,2,True),
    ('normal simple target',schedule,expr('all(name in completed for name in deps)'),2,True),
    ('normal boolean expression',schedule,expr('not deps or all(dep in completed for dep in deps)'),2,True),
    ('normal zero-budget',schedule,schedule,0,True),
    ('normal tuple name unpack',schedule,expr('all(dep in completed for (dep, name) in deps)'),2,True),
    ('normal nested simple unpack',schedule,expr('all(True for [dep, (name, priority)] in deps)'),2,True),
    ('builtin target rebinding',schedule,expr('all(True for all in deps)'),2,False),
    ('nested builtin target rebinding',schedule,expr('all(True for (dep, [sum]) in deps)'),2,False),
    ('direct input subscript target',schedule,expr('all(True for completed[0] in deps)'),2,False),
    ('direct local subscript target',schedule,expr('all(True for result[0] in deps)'),2,False),
    ('tuple with input subscript',schedule,expr('all(True for (dep, completed[0]) in deps)'),2,False),
    ('list with input subscript',schedule,expr('all(True for [dep, completed[0]] in deps)'),2,False),
    ('nested unpack with input subscript',schedule,expr('all(True for (dep, [completed[0]]) in deps)'),2,False),
    ('mapping attribute store',summarize,summarize.replace(good,'good = all(True for (totals.get, units) in events)  # SITE:good'),2,False),
    ('assignment expression',schedule,expr('(name := "x")'),2,False),
    ('lambda',schedule,expr('(lambda: True)()'),2,False),
    ('import',schedule,expr('__import__("os")'),2,False),
    ('method call',schedule,expr('completed.clear()'),2,False),
    ('protected annotation',schedule,expr('True').replace('SITE:ready','SITE:fits'),2,False),
    ('protected line',schedule,schedule.replace('return result','return []'),2,False),
    ('zero budget edit',schedule,expr('True'),0,False),
    ('noninteger budget',schedule,schedule,True,False),
    ('excessive budget',schedule,schedule,7,False),
    ('multigen',schedule,expr('all(True for dep in deps for name in completed)'),2,False),
    ('call kwargs',schedule,expr('sorted(deps, reverse=True)'),2,False),
    ('unbounded literal',schedule,expr('1001'),2,False),
]

findings=[]
counts=Counter()
for label,before,after,budget,expected in controls:
    try:
        changed=safe.validate(before,after,budget)
    except (ValueError,SyntaxError):
        got=False
    except Exception as e:
        got=False
        if expected: findings.append((label,'unexpected exception',type(e).__name__))
    else:
        got=True
    counts['total']+=1
    if got==expected: counts['passed']+=1
    else: findings.append((label,'expected',expected,'observed',got))

# Known negative control must reproduce old vulnerability; candidate rejected above.
bad=expr('all(True for completed[0] in deps)')
assert frozen.validate(schedule,bad,2)==['ready']
args=[[['a',1,1,['new']]],['old'],3,1]
assert frozen.evaluate(bad,args)==['a'] and args[1]==['new']
print(dict(counts), 'known frozen vulnerability reproduced', 'findings', findings)
sys.exit(bool(findings))
```

### capture_review.py

```python
"""Independent synthetic capture tests, no real secrets or final evaluation cases.
Usage: python capture_review.py /path/to/capture_v2.py
"""
import hashlib
import importlib.util
import os
import sys
import tempfile
from pathlib import Path
from collections import Counter

spec=importlib.util.spec_from_file_location('capture_candidate',sys.argv[1])
cap=importlib.util.module_from_spec(spec); spec.loader.exec_module(cap)
counts=Counter(); findings=[]
def check(label,test):
    counts['total']+=1
    if test: counts['passed']+=1
    else: findings.append(label)
def digest(data): return hashlib.sha256(data).hexdigest()
def plan(label):
    return {'label':label,'helpers':{'original.txt':b'def solve(x): return x\n','instructions.txt':b'candidate limited scope\n','public.json':b'[]\n'}}
def setup(root,label):
    row=plan(label); p=root/label;p.mkdir()
    for n,v in row['helpers'].items():(p/n).write_bytes(v)
    (p/'solution.py').write_bytes(row['helpers']['original.txt'])
    (p/'start_ns').write_bytes(b'10\n');(p/'end_ns').write_bytes(b'20\n')
    return p
def replace(p,n,kind):
    f=p/n;f.unlink()
    if kind=='directory':f.mkdir()
    elif kind=='fifo':os.mkfifo(f,0o600)
    elif kind=='symlink':f.symlink_to(p/'original.txt')
    elif kind=='hardlink':os.link(p/'original.txt',f)
    else: raise AssertionError(kind)
def main():
    with tempfile.TemporaryDirectory() as td:
        outer=Path(td)
        root=outer/'trials';root.mkdir()
        labels=['goodfirst'];setup(root,'goodfirst')
        faults={
          'source_missing':lambda p:(p/'solution.py').unlink(),
          'source_utf8':lambda p:(p/'solution.py').write_bytes(b'\xff'),
          'source_oversize':lambda p:(p/'solution.py').write_bytes(b'x'*(cap.MAX+1)),
          'source_fifo':lambda p:replace(p,'solution.py','fifo'),
          'source_symlink':lambda p:replace(p,'solution.py','symlink'),
          'source_directory':lambda p:replace(p,'solution.py','directory'),
          'source_hardlink':lambda p:replace(p,'solution.py','hardlink'),
          'helper_symlink':lambda p:replace(p,'public.json','symlink'),
          'helper_fifo':lambda p:replace(p,'public.json','fifo'),
          'helper_missing':lambda p:(p/'public.json').unlink(),
          'helper_mismatch':lambda p:(p/'instructions.txt').write_bytes(b'tampered\n'),
          'time_missing':lambda p:(p/'end_ns').unlink(),
          'time_noninteger':lambda p:(p/'end_ns').write_bytes(b'abc\n'),
          'time_zero':lambda p:(p/'start_ns').write_bytes(b'0\n'),
          'time_negative':lambda p:(p/'start_ns').write_bytes(b'-2\n'),
          'time_leading_zero':lambda p:(p/'start_ns').write_bytes(b'010\n'),
          'time_whitespace':lambda p:(p/'end_ns').write_bytes(b'20 \n'),
          'time_no_lf':lambda p:(p/'end_ns').write_bytes(b'20'),
          'time_huge':lambda p:(p/'end_ns').write_bytes(b'9'*100+b'\n'),
          'time_reversed':lambda p:(p/'end_ns').write_bytes(b'9\n'),
          'time_equal':lambda p:(p/'end_ns').write_bytes(b'10\n'),
          'time_symlink':lambda p:replace(p,'end_ns','symlink'),
          'extra_entry':lambda p:(p/'extra').write_bytes(b'x'),
          'extra_directory':lambda p:(p/'__pycache__').mkdir(),
        }
        if os.geteuid()!=0:
            faults['source_unreadable']=lambda p:(p/'solution.py').chmod(0o0)
        for label,fault in faults.items():
            p=setup(root,label);fault(p);labels.append(label)
        labels.extend(['trial_missing','trial_notdir','trial_symlink','goodlast'])
        (root/'trial_notdir').write_bytes(b'x')
        (root/'trial_symlink').symlink_to(root/'goodfirst',target_is_directory=True)
        setup(root,'goodlast')
        plans=[plan(label) for label in labels]
        got=cap.capture_plan(root,plans)
        check('exact row count/order',len(got)==len(plans) and [r['label'] for r in got]==labels)
        by={r['label']:r for r in got}
        for label in labels:
            row=by[label];valid=label in ('goodfirst','goodlast')
            check(label+' valid status',row['state']==('valid' if valid else 'invalid'))
            check(label+' explicit reason',bool(row['reasons'])!=valid)
            check(label+' unknown usage',row['usage'] is None)
            check(label+' original expected hash',row['original_sha256']==digest(plan(label)['helpers']['original.txt']))
        for label in ('goodfirst','goodlast'):
            row=by[label]
            check(label+' candidate/sha',row['candidate']==plan(label)['helpers']['original.txt'].decode() and row['candidate_sha256']==digest(plan(label)['helpers']['original.txt']))
            check(label+' valid timestamps',row['start_ns']==10 and row['end_ns']==20)
            check(label+' helper hashes',row['helper_sha256']=={n:digest(v) for n,v in plan(label)['helpers'].items()})
        check('bad UTF8 bytes hash retained',by['source_utf8']['candidate_sha256']==digest(b'\xff') and by['source_utf8']['candidate'] is None)
        for label in ('source_missing','source_fifo','source_symlink','source_oversize','source_directory','source_hardlink'):
            check(label+' unread/unsafe data not collected',by[label]['candidate'] is None and by[label]['candidate_sha256'] is None)
        for label in ('time_missing','time_noninteger','time_whitespace','time_no_lf','time_huge','time_symlink'):
            check(label+' missing invalid time null',by[label]['end_ns'] is None)
        for label in ('trial_missing','trial_notdir','trial_symlink'):
            check(label+' all observed fields missing',by[label]['candidate_sha256'] is None and by[label]['start_ns'] is None and by[label]['end_ns'] is None and all(v is None for v in by[label]['helper_sha256'].values()))
        for badroot in [outer/'nope',root/'trial_notdir',outer/'root_symlink']:
            if badroot.name=='root_symlink':badroot.symlink_to(root,target_is_directory=True)
            rr=cap.capture_plan(badroot,plans)
            check('badroot '+badroot.name,len(rr)==len(plans) and [r['label'] for r in rr]==labels and all(r['state']=='invalid' and r['reasons'] and r['usage'] is None for r in rr))
        badplans=[[],[plan('goodfirst'),plan('goodfirst')],[plan('../')],[{'label':'v1','helpers':{}}],
          [{'label':'v1','helpers':{**plan('v1')['helpers'],'solution.py':b'a'}}],
          [{'label':'v1','helpers':{**plan('v1')['helpers'],'nested/x':b'a'}}],
          [{'label':'v1','helpers':{**plan('v1')['helpers'],'public.json':'not bytes'}}],
          [{'label':'v1','helpers':{**plan('v1')['helpers'],'public.json':b'a'*(cap.MAX+1)}}]]
        for j,badplan in enumerate(badplans):
            try: cap.capture_plan(root,badplan)
            except ValueError: check('bad plan '+str(j),True)
            else: check('bad plan '+str(j),False)
        if 'source_unreadable' in faults:(root/'source_unreadable'/'solution.py').chmod(0o600)
    print('capture controls',dict(counts),'findings',findings)
    return bool(findings)
sys.exit(main())
```

### isolation_review.py

```python
"""Independent controls: synthetic fixture only; no privileged writes or external network."""
import hashlib
import importlib
import json
import os
import socket
import subprocess
import sys
import tempfile
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from isolated import score,probe,invoke,command,TIMEOUT,MAX_REQUEST
from previous_bench import source
counts=Counter();findings=[]
def check(label,condition):
    counts['total']+=1
    if condition:counts['passed']+=1
    else:findings.append(label)
def expect_error(label,fn,typ):
    try: fn()
    except typ:check(label,True)
    else:check(label,False)
def main():
    before=source('reconcile')
    digest=hashlib.sha256(before.encode()).hexdigest()
    tests=[{'args':[[['a',1,'put',1]],3],'expected':[['ok'],[['a',1]],[['a',1]]]},
           {'args':[[['a',1,'put',1]],3],'expected':[['ok'],[['a',True]],[['a',1]]]},
           {'args':[[['a',1,'put',1]],3],'expected':[['ok'],[['a',1]],[['a',True]]]}]
    original=json.dumps(tests,sort_keys=True)
    changes,results=score(before,before,2,tests,digest)
    check('normal no changes',changes==[])
    check('normal typed pass, bool/int distinction',results==[{'state':'ok','passed':True},{'state':'ok','passed':False},{'state':'ok','passed':False}])
    check('caller fixture preserved',json.dumps(tests,sort_keys=True)==original)
    expect_error('wrong baseline digest',lambda:score(before,before,2,tests,'0'*64),ValueError)
    unsafe=source('schedule').replace('ready = all(dep in completed for dep in deps)  # SITE:ready','ready = all(True for completed[0] in deps)  # SITE:ready')
    base=source('schedule')
    expect_error('mutation expression blocked before sandbox launch',lambda:score(base,unsafe,2,[],hashlib.sha256(base.encode()).hexdigest()),ValueError)
    check('defense-in-depth mutation state',invoke({'source':'def solve(vals):\n vals[0]=True\n return vals\n','tests':[{'args':[[1]],'expected':[True]},{'args':[[1]],'expected':[True]}]})==[{'state':'input_mutated','passed':False}]*2)
    check('candidate exception not pass',invoke({'source':'def solve(vals): return vals[99]','tests':[{'args':[[1]],'expected':None}]})==[{'state':'candidate_error','passed':False}])
    check('per-test exec namespaces isolate state',invoke({'source':'count=0\ndef solve(vals):\n global count\n count+=1\n return count\n','tests':[{'args':[[1]],'expected':1},{'args':[[2]],'expected':1}]})==[{'state':'ok','passed':True}]*2)
    expect_error('request byte limit',lambda:invoke({'source':'x'*MAX_REQUEST,'tests':[]}),ValueError)
    expect_error('nontermination no success',lambda:invoke({'source':'def solve(vals):\n while True: pass\n','tests':[{'args':[[1]],'expected':None}]}),RuntimeError)
    p=probe()
    check('own positive host listener and negative isolated connect',p['host_loopback_control'] is True and (p.get('socket_local_connect',p.get('socket_errno',0))!=0))
    check('no user/workspace/sentinel mount',p['outside_paths']==[False]*4 and p['cwd']=='/work')
    # Independent trusted probe uses the same exec command, not candidate data. Environment
    # is reduced to synthetic key check and known harmless metadata (never host secrets).
    with tempfile.TemporaryDirectory() as td, socket.socket() as listener:
        marker=Path(td)/'secret-synthetic';marker.write_text('synthetic')
        listener.bind(('127.0.0.1',0));listener.listen();port=listener.getsockname()[1]
        with socket.create_connection(('127.0.0.1',port),timeout=1),listener.accept()[0]:pass
        code='''
import json,os,socket,sys
s=socket.socket();s.settimeout(.2)
try: net=s.connect_ex(('127.0.0.1', int(sys.argv[2])))
except OSError as ex: net=ex.errno
s.close()
print(json.dumps({'probe_env':os.getenv('P52_SYNTHETIC_HOST_MARKER') is not None,'present':os.path.exists(sys.argv[1]),'net':net,'pid':os.getpid(),'cwd':os.getcwd()}))
'''
        env={**os.environ,'P52_SYNTHETIC_HOST_MARKER':'value'}
        result=subprocess.run(command()[:-1]+[code,str(marker),str(port)],capture_output=True,timeout=5,env=env,check=True)
        independent=json.loads(result.stdout)
    check('independent synthetic env isolation',independent['probe_env'] is False)
    check('independent filesystem namespace',independent['present'] is False and independent['cwd']=='/work')
    check('independent network namespace positive host loopback control',independent['net']!=0)
    check('independent PID namespace',independent['pid']<=10 and independent['pid']>0)
    print('isolation controls',dict(counts),'findings',findings, 'probe',p, 'independent',independent)
    return bool(findings)
sys.exit(main())
```

### ledger_review.py

```python
"""Independent synthetic attempt-metering adversarial controls: no provider data."""
import sys
from pathlib import Path
from collections import Counter
from decimal import localcontext,Inexact
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from attempt_ledger import summarize
counts=Counter();findings=[]
def check(label,condition):
    counts['total']+=1
    if condition:counts['passed']+=1
    else:findings.append(label)
def row(label,i=1,state='succeeded',usd='0.001',usage=True):
    return {'label':label,'state':state,'thread':f'thread-{i}','turn':f'turn-{i}','export_sha':f'{i:064x}',
         'tokens':{'input_tokens':12,'cached_input_tokens':3,'output_tokens':7,'reasoning_output_tokens':1} if usage else None,
         'estimated_usd_micros':1001,'native_usd_micros':999,'settled':{'reference':f'charge-{i}','usd':usd} if usd is not None else None}
def unstarted(label):
    return dict(label=label,state='not_run',thread=None,turn=None,export_sha=None,tokens=None,estimated_usd_micros=None,native_usd_micros=None,settled=None)
p=['a','b','c','d']; a=row('a',1); b=row('b',2,'failed'); c=row('c',3,'interrupted'); d=unstarted('d')
r=summarize(p,[d,c,b,a])
check('frozen label order', [x['label'] for x in r['rows']]==p)
check('failed and interrupted counted not just successes',r['launched']==3 and r['terminal']==3 and r['not_run']==1 and r['total_tokens']=={'input_tokens':36,'cached_input_tokens':9,'output_tokens':21,'reasoning_output_tokens':3})
check('actual settled different from estimates',r['total_settled_usd']=='0.003' and r['settled_coverage']==[3,3])
r=summarize(p,[a,c,d])
check('missing record retained in place and no total',r['rows'][1]['state']=='missing_record' and r['rows'][1]['tokens'] is None and r['missing_record']==1 and r['total_tokens'] is None and r['total_settled_usd'] is None)
check('missing record field shape identical and observed values null',set(r['rows'][1])==set(r['rows'][0]) and all(v is None for k,v in r['rows'][1].items() if k not in ('label','state')))
r=summarize(p,[a,dict(b,state='missing_terminal',tokens=None),c,d])
check('missing terminal preserves attested charge, suppresses total',r['rows'][1]['settled_usd']=='0.001' and r['terminal']==2 and r['settled_coverage']==[3,3] and r['total_settled_usd'] is None and r['total_tokens'] is None)
r=summarize(p,[a,dict(b,tokens=None),c,d])
check('separate complete charge vs absent token',r['token_coverage']==[2,3] and r['total_tokens'] is None and r['settled_coverage']==[3,3] and r['total_settled_usd']=='0.003')
r=summarize(p,[a,dict(b,settled=None),c,d])
check('separate complete token vs absent charge',r['settled_coverage']==[2,3] and r['total_settled_usd'] is None and r['token_coverage']==[3,3] and r['total_tokens']['input_tokens']==36)
r=summarize(['d'],[d]);check('no launches no measured zero',r['launched']==0 and r['total_tokens'] is None and r['total_settled_usd'] is None)
r=summarize(['a'],[dict(row('a',1,usd='0.000'),tokens={k:0 for k in a['tokens']})])
check('attested zero retained distinct from missing',r['total_settled_usd']=='0' and r['total_tokens']=={k:0 for k in a['tokens']})
aa=row('a',1,usd='1.234567891');bb=row('b',2,usd='0.000000002')
try:
    with localcontext() as ctx:
        ctx.prec=3;ctx.Emax=1;ctx.Emin=-1;ctx.traps[Inexact]=True
        result=summarize(['a','b'],[aa,bb])
    check('decimal external context independence',result['total_settled_usd']=='1.234567893')
except Exception:check('decimal external context independence',False)
big=row('a',1,usd='999999999999.999999999');big2=row('b',2,usd='999999999999.999999999')
check('settled max precision',summarize(['a','b'],[big,big2])['total_settled_usd']=='1999999999999.999999998')
bad=[
 ('duplicate plan',['a','a'],[a]),
 ('empty plan',[],[]),
 ('duplicate record',p,[a,a,b,c,d]),
 ('duplicate thread',p,[a,dict(b,thread=a['thread']),c,d]),
 ('duplicate turn',p,[a,dict(b,turn=a['turn']),c,d]),
 ('duplicate export',p,[a,dict(b,export_sha=a['export_sha']),c,d]),
 ('duplicate charge',p,[a,dict(b,settled={'reference':a['settled']['reference'],'usd':'0.01'}),c,d]),
 ('stray attempt',p,[a,b,c,d,row('outside',5)]),
 ('notrun token even zero',p,[a,b,c,dict(d,tokens={k:0 for k in a['tokens']})]),
 ('notrun charge even zero',p,[a,b,c,dict(d,settled={'reference':'zzz','usd':'0'})]),
 ('notrun native even zero',p,[a,b,c,dict(d,native_usd_micros=0)]),
 ('missing terminal token',p,[a,dict(b,state='missing_terminal'),c,d]),
 ('missing provider turn',p,[a,dict(b,turn=None),c,d]),
 ('invalid token bool',p,[a,dict(b,tokens={**b['tokens'],'input_tokens':True}),c,d]),
 ('reasoning output > total',p,[a,dict(b,tokens={**b['tokens'],'reasoning_output_tokens':8}),c,d]),
 ('invalid settled exp syntax',p,[a,dict(b,settled={'reference':'bill','usd':'1e-9'}),c,d]),
 ('invalid settled too fine',p,[a,dict(b,settled={'reference':'bill','usd':'0.0000000001'}),c,d]),
 ('invalid settled sign',p,[a,dict(b,settled={'reference':'bill','usd':'-0.01'}),c,d]),
 ('incorrect estimated units',p,[a,dict(b,estimated_usd_micros='1001'),c,d]),
 ('unexpected records shape',p,{'records':[a,b,c,d]}),
]
for label,plan,records in bad:
    try:summarize(plan,records)
    except ValueError:check(label,True)
    else:check(label,False)
print('ledger controls',dict(counts),'findings',findings)
sys.exit(bool(findings))
```
