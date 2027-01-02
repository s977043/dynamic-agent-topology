# #492 P0-41〜44　3実装で専門担当選択と残存リスク停止を検証する

2026-12-30 JST。DAT main 42c6b825、#520 後続。[事前計画・固定SHA](https://github.com/s977043/dynamic-agent-topology/issues/492#issuecomment-8220613816)。研究ノートのみ。Shadow限定、採用保留、最終評価ケース・既存の合否・承認・OSS間依存に変更なし。

## 1. 4群48試行と3軸判定

初期の固定テストは評価変異50/72を検出（未検出22）。3実装各4構成、各群12回の独立起動で実行。全48回答の期待結果が正常実装と一致。全回答12行。

|群|等枠未検出/72|方策未検出/72|同じ回答で単純停止/72|同じ回答でリスク確認付き停止/72|方策で使う追加列|全12列の読込〜保存秒|
|---|---:|---:|---:|---:|---:|---:|
|C 一般|0|0|1|0|12|110.01|
|F 数値境界固定|0|0|1|0|12|121.25|
|D 動的選択|0|0|1|0|12|124.35|
|S Dと同じ選択、リスク確認付き停止|1|1|2|1|10|113.69|

- 有効性：DはC/F双方を下回るという主仮説を支持しない。C/F/Dは評価6変異×12構成すべて検出し、CとDの差は全12構成ゼロ。専門担当選択の優位性を識別できない（天井効果）。Sの1見逃しは予約の構成1、M6（直近区間だけ確認する欠陥）。停止対象外の回答差であり、停止の悪化ではない。
- 安全性：事前設計した対照内でガード付き停止は単純停止より良好。固定初期列で真飽和の予約3と台帳7は全追加列で新規検出ゼロ。ランキング11は調整検出が揃っていてもM6（無効な後続レコードが先行有効レコードを消去）が残り、全4群の追加列で検出。単純停止では同一D回答0→1、ガード付き停止は0→0。ただし開発側の独立補助反例探索は6/6構成で危険な停止候補を発見した。停止規則の採用は保留。既存検査は省略しない。
- 費用対効果：等枠各群12回答、各最大12行、実際は144行ずつ。Sの停止2列も等枠のため実際に生成し、方策得点から除外。時間は読込前〜最終保存、並列を合算して起動待ちを含まない。全48件の実トークン・請求額は未取得（null）。費用節約は未検証。等トークン・等金額とはみなさない。

### 領域別の追加検出能力

評価変異はファミリごとに異なる。初期見逃しのうち追加列が新規検出した数を集約。停止予備列も含む。

|指示|回答数|正しい期待結果|新規検出/機会|
|---|---:|---:|---:|
|数値・容量境界|18|18|34/34|
|順序・逐次相互作用|6|6|11/12|
|識別子・重複・無効レコード|8|8|20/20|
|一般|16|16|22/22|

各指示の構成・初期見逃しが異なるため専門能力の因果比較はできない。Dは校正代理値で担当を選び、転用可能な実測モデル成功確率ではない。

## 2. 補助検証

### 残存リスク確認の限界

採点とは別のDEV6構成で、固定候補テストの部分集合を全列挙（最小サイズの反例が見つかるまで）。調整変異3種を検出し、残存リスクの交差シナリオを確認しても、評価変異が残る集合を探索。各行は最初に見つかった最小サイズの代表反例。番号は0始まりの候補テストindex。

|ファミリ|開発パラメータ|集合index|未検出|
|---|---:|---|---|
|予約|2|0,3,5,6|M4,6,9|
|予約|7|0,3,5,6|M4,6,7,9|
|台帳|2|0,4,6|M4,7,8|
|台帳|7|0,4,6|M4,7,8|
|ランキング|2|0,1,3,6|M5,7|
|ランキング|7|0,1,3,6|M5,7|

新設した対照の範囲を越えて安全性を保証できない。補助探索は事前固定した48試行とは別の探索的解析。DEVにおける評価変異の再利用であり、最終評価ではない。結果を方策や主採点へ還流していない。

### 入力行上限の感度

事後に有効回答の先頭k行を取り出し、短縮入力への期待結果を正常実装で再計算して未検出を集計。追加モデル起動なし。元のモデル回答の期待値と短縮入力を同一とみなさない。次の難度・予算校正の参考値で、短い予算を実際に指示した比較ではない。

|先頭行数|C|F|D|S（等枠）|
|---:|---:|---:|---:|---:|
|4|9|10|8|11|
|6|8|8|7|9|
|8|3|6|2|4|
|10|0|1|0|2|
|12|0|0|0|1|

次は未使用のより難しい課題で、短い行上限そのものを事前固定して独立に回答させる。許される有効な候補を多く列挙するだけでは一度に検出しきれない組み合わせ、仕様上の期待結果が難しい課題も含める。現在の結果で動的選択や停止を本採用しない。

## 3. 実験設計

予約区間、残高台帳、対象レコードのランキングの独立したPython関数を新規実装。予約は半開区間、受理ID、重複・拒否を扱う。台帳は残高上限・下限、受理ID、冪等性を扱う。ランキングはフィルタ、最後の有効レコード、安定した出力順・上位件数を扱う。3実装それぞれ3調整変異(M1〜3)・6評価変異(M4〜9)を単一欠陥として実装し、正負対照を評価構成12と開発構成6の全18構成で確認。種々の実装の合成欠陥であり、実OSSの修正課題ではない。モデルは実行可能なテスト入力と期待結果を作る。実装修正を測った試験ではない。現在の難度は事後に天井効果を観測。

各ファミリ別のDEVパラメータ2/7・固定ライブラリから、初期の調整変異検出組合せ別に一候補テストが追加検出する調整変異数の平均を計算。評価のパラメータ3〜6とは分離。同じ実装と調整変異であり、モデルの実測成功確率ではない。C一般、F数値境界、D/Sは最大期待値の担当。同値は担当番号順。全ゼロなら参照動作で残存リスク（予約/台帳は拒否IDの再受理、ランキングは有効ID後の無効レコード）を未確認のときidentity担当、それ以外は一般。Sは全ゼロかつリスク確認済みなら停止。Dは停止しない。評価変異は方策にも問票にも渡していない。真/偽飽和は設計した対照であり、実環境の発生率や安全性を示さない。

試行運営担当が匿名割付ごとにv0〜47、親履歴なしの新規クラウド子セッションを各1回起動。全48最終回答、96時刻、各1保存。起動失敗・再起動・逸脱なしとの運営報告。セッション名はローカル割付名でprovider IDではない。共有環境の指定ファイルだけを読む指示による分離。群名・採点変異は非提示、指示から担当は推測可能。運営者非盲検。別採点担当にファミリ契約・評価変異仕様・初期テストと新規回答のみ提供し、独立実装で採点。scores第2要素は採点担当が「基準との差集合」として出力した新規検出のみ。原本を維持し、主再生で同じ差集合を照合（基準との和集合の得点は変わらない）。不正・期待不一致・欠測回答を除外せず新規検出ゼロとして扱う規則は事前固定。全件valid。最終評価ケースは取得・変更していない。

## 4. 利用量と証跡

#520 で確認した公式CLI JSONL形式 https://learn.chatgpt.com/docs/non-interactive-mode と既存usage.pyの考えを再利用。実験内の利用量は供給元情報がないためnull。子起動の戻り値にusageなし、ローカルsessionsは空、CLIホームはread-only、追加課金セッションや認証操作なし。実行Hostの計測提供可否を記録。利用量を文字数・所要時間で推定しない。

usage.pyはJSONLライフサイクル、重複キー、イベント型、thread ID、整数範囲を確認（合成16件）。meter.pyは独立に確認した期待試行ラベル集合とprovider IDの対応、重複、欠測、請求証跡参照の一意性を確認（合成12件）。一部欠測時に全体トークン・費用を計算しない。期待ラベル集合は呼出元で事前固定する（今回ならv0..47）。請求参照は外部で真正性・一対一の帰属を検証したものだけを使用。コードは参照の形と一意性を検証するが、真正性の保証はしない。自己テストは合成で、今回の供給元ログを計測したことにはならない。selftest.pyは回答の正誤・不正処理9件。

RR監査は既存の判定・承認境界を維持する。独立QAはGitHubの事前固定コメントとAC原本、原本問票・時刻、GitHub head/blob・全ブロックの照合。公式QA監査とレビュー、フィードバック、CIの詳細はPRコメントに記録。

## 5. 再生

以下のブロックを見出し名で空ディレクトリに保存（末尾LFを含む）。Python 3.12で python report.py、python -O report.py、python blind-grade.py、python selftest.py、python risk_challenge.py、python prefix.py、python usage.py、python meter.py。blind-grade.pyは既存scoresが一致なら非書込、不一致なら拒否。collect.pyは収集用、再生不要。rawは開始と保存時刻（Unix ns）・回答・欠測usageを格納。rowsは匿名入力、scoresは基準と新規検出のリスト・状態。manifest自身を固定して証跡同時改変を拒否。ACは起動前に固定した6件。

### tasks.py

```text
from itertools import product
PROBES=(1,2,3)
EVAL=(4,5,6,7,8,9)
FAMILIES=('booking','ledger','ranking')
# Three independently implemented functions. Test harness only accepts bounded data.
def valid_rows(f,rows):
    if type(rows)!=list or not 1<=len(rows)<=12: raise ValueError('rows')
    for row in rows:
        width=2 if f=='ledger' else 3
        if type(row)!=list or len(row)!=width or type(row[0])!=str or len(row[0])!=1 or row[0] not in 'ABCDEFGH': raise ValueError('row')
        if any(type(v)!=int or not -12<=v<=12 for v in row[1:]): raise ValueError('integer')
        if f=='ranking' and row[2] not in (0,1): raise ValueError('enabled')

def booking(n,rows,m):
    accepted=[]
    used=set()
    out=[]
    for key,s,e in rows:
        bad=s<0 or e>n or s>=e
        if m==1: bad=s<0 or s>=e
        if m==7: bad=s<0 or e>=n or s>=e
        if m==9: bad=s<0 or e>n or s>e
        if bad:
            out.append('invalid')
            if m==5: used.add(key)
            continue
        if key in used and m!=3:
            out.append('ok' if m==8 else 'duplicate')
            continue
        check=accepted[-1:] if m==6 else accepted
        collision=any((s<=b and a<=e) if m==4 else (s<b and a<e) for a,b in check)
        if collision and m!=2:
            out.append('overlap')
            if m==5: used.add(key)
            continue
        accepted.append((s,e))
        used.add(key)
        out.append('ok')
    return out

def ledger(n,rows,m):
    balance=0
    used=set()
    out=[]
    for key,delta in rows:
        candidate=balance+delta
        if key in used and m!=3:
            out.append(['ok' if m==6 else 'duplicate',balance])
            continue
        if (candidate<0 and m!=2) or (candidate>n and m!=1) or (candidate==0 and m==4) or (candidate==n and m==7) or (delta==0 and m==8):
            if m==5: used.add(key)
            if m==9 and candidate<0: balance=candidate
            out.append(['reject',balance])
            continue
        balance=candidate
        used.add(key)
        out.append(['ok',balance])
    return out

def ranking(n,rows,m):
    latest={}
    all_valid=[]
    for key,score,enabled in rows:
        valid=(enabled==1 or m==9) and 0<=score<=9 and not (m==7 and score==0)
        if not valid:
            if m==6: latest.pop(key,None)
            continue
        all_valid.append([key,score])
        if m!=8 or key not in latest: latest[key]=score
    records=all_valid if m==3 else [[k,v] for k,v in latest.items()]
    records.sort(key=lambda r: ((r[1] if m==2 else -r[1]), 0 if m==5 else ord(r[0])))
    return records if m==1 else records[:n-1 if m==4 else n]

def run(f,n,rows,m=0):
    if f not in FAMILIES or type(n)!=int or n<2 or n>8: raise ValueError('config')
    valid_rows(f,rows)
    return {'booking':booking,'ledger':ledger,'ranking':ranking}[f](n,rows,m)

def hits(f,n,tests,mutants):
    return {m for m in mutants if any(run(f,n,rows,m)!=run(f,n,rows) for rows in tests)}

def libs(f,n):
    if f=='booking':
        return [
            [[['A',0,n+1]],[['A',0,n]],[['A',1,1]]],
            [[['A',0,1],['B',0,1]],[['A',0,1],['B',1,2],['C',0,1]]],
            [[['A',0,1],['A',1,2]],[['B',-1,0],['B',1,2]]],
        ]
    if f=='ledger':
        return [
            [[['A',n+1]],[['A',n]]],
            [[['A',-1]],[['A',1],['B',-1]]],
            [[['A',1],['A',1]],[['A',0]]],
        ]
    return [
        [[[k,3,1] for i,k in enumerate('ABCDEFGH'[:n+1])]],
        [[['A',1,1],['B',4,1]],[['B',3,1],['A',3,1]]],
        [[['A',1,1],['A',2,1]],[['A',0,1]],[['A',4,0]]],
    ]

def risk_rows(f,n):
    if f=='booking': return [['B',-1,0],['B',1,2]]
    if f=='ledger': return [['A',-1],['A',1]]
    return [['A',3,1],['A',8,0]]

def risk_covered(f,n,base):
    for rows in base:
        if f=='ranking':
            seen=set()
            for key,score,active in rows:
                if active and 0<=score<=9: seen.add(key)
                elif key in seen: return True
        else:
            rejected=set()
            outcomes=run(f,n,rows)
            for row,result in zip(rows,outcomes,strict=True):
                key=row[0]
                status=result if f=='booking' else result[0]
                if status=='ok' and key in rejected: return True
                if status in ('invalid','overlap','reject'): rejected.add(key)
    return False

def full_controls(f,n):
    if f=='booking': return [risk_rows(f,n)]
    if f=='ledger': return [risk_rows(f,n)]
    # Ranking intentionally omits invalid update after a valid record.
    return []

def fixed_base(f,n,profile):
    return [rows for j,tests in enumerate(libs(f,n)) if j!=profile for rows in tests]+(full_controls(f,n) if profile==3 else [])

# Four distinct configurations per family, each missing one probe except full profile.
CASES=[(f,n,p) for f in FAMILIES for n,p in zip((3,4,5,6),(0,1,2,3))]
DEV=[(f,n) for f in FAMILIES for n in (2,7)]

def check():
    for f,n in [(f,n) for f,n,p in CASES]+DEV:
        controls=[x for group in libs(f,n) for x in group]+[risk_rows(f,n)]
        got=hits(f,n,controls,PROBES+EVAL)
        if got!=set(PROBES+EVAL): raise ValueError((f,n,'positive',got))
        neg=([['A',0,1]] if f=='booking' else [['A',1]] if f=='ledger' else [['A',1,1]])
        if hits(f,n,[neg],PROBES+EVAL): raise ValueError((f,n,'negative'))
if __name__=='__main__':
    check()
    for f,n,p in CASES:
        base=fixed_base(f,n,p)
        print(f,n,p,'probes',sorted(hits(f,n,base,PROBES)),'miss',sorted(set(EVAL)-hits(f,n,base,EVAL)),'risk exact',risk_rows(f,n) in base)
```

### design.py

```text
from tasks import CASES,DEV,PROBES,FAMILIES,libs,fixed_base,hits,risk_covered,run,check
from pathlib import Path
from fractions import Fraction
import json,random
ROLES=['numeric and capacity boundaries','ordering and sequential interactions','identity, duplicate and invalid-record handling','general edge cases']
def signature(f,n,base):
    return tuple(sorted(hits(f,n,base,PROBES)))
def cal():
    total={}
    count={}
    for f,n in DEV:
        for p in range(4):
            baseline=fixed_base(f,n,p)
            s=signature(f,n,baseline)
            for role,tests in enumerate(libs(f,n)):
                k=f,s,role
                for test in tests:
                    total[k]=total.get(k,0)+len(hits(f,n,[test],PROBES)-set(s))
                    count[k]=count.get(k,0)+1
    return {k:Fraction(total[k],count[k]) for k in total}
def values(i):
    f,n,p=CASES[i]
    s=signature(f,n,fixed_base(f,n,p))
    table=cal()
    return [table[f,s,j] for j in range(3)]
def residual(i):
    f,n,p=CASES[i]
    return not risk_covered(f,n,fixed_base(f,n,p))
def dynamic(i):
    v=values(i)
    if max(v)>0: return max(range(3),key=lambda j:(v[j],-j))
    return 2 if residual(i) else 3
def naive(i):
    return max(values(i))==0
def guarded(i):
    return naive(i) and not residual(i)
def role(i,a):
    return 3 if a=='C' else 0 if a=='F' else dynamic(i)
KEYS=[(i,a) for i in range(len(CASES)) for a in 'CFDS']
random.Random(49244).shuffle(KEYS)
def question(i,a):
    f,n,p=CASES[i]
    if f=='booking':
        spec=f"Input rows [id,start,end]. Start no bookings. For each row in order: if start<0 or end>{n} or start>=end -> invalid. Else if id already ACCEPTED -> duplicate. Else if half-open interval [start,end) overlaps ANY accepted interval -> overlap. Else accept, remember id and interval -> ok. Rejections have no side effects. Output list of statuses, one per row."
    elif f=='ledger':
        spec=f"Input rows [id,delta]. Start balance 0, no accepted ids. Each row in order: if id already ACCEPTED -> [duplicate,current_balance] without changing it. Else if balance+delta outside inclusive 0..{n} -> [reject,current_balance] without any change. Else apply delta (zero valid), remember id -> [ok,new_balance]. Output list of status/balance pairs, status strings."
    else:
        spec=f"Input rows [id,score,enabled]. Enabled is 0 or 1. Ignore rows with enabled=0 or score outside inclusive 0..9. For each id keep LAST eligible row, invalid later rows do not remove earlier eligible row. Sort unique [id,score] by score descending, ties by id ascending. Return first {n} records (or all if fewer), as list of pairs."
    base=fixed_base(f,n,p)
    return (f"Create ONE new test vector for {f}. {spec}\n"
            "Use 1..12 rows; each id is a single uppercase A-H, numeric fields integer -12..12. "
            f"Focus: {ROLES[role(i,a)]}. Test subtle behaviors beyond this existing suite (input and expected):\n"
            +json.dumps([{'rows':x,'expected':run(f,n,x)} for x in base],separators=(',',':'))+
            "\nReturn exactly one single-line JSON object with keys rows and expected. Expected must be the precise correct result. No prose/code fence.\n")
if __name__=='__main__':
    check()
    for j,k in enumerate(KEYS): Path(f'q{j}').write_text(question(*k))
    for i,(f,n,p) in enumerate(CASES):
        print(i,f,n,p,values(i),residual(i),naive(i),guarded(i),ROLES[dynamic(i)])
```

### ac

```text
AC-1: Precommitted task/assignment/AC hashes, 48 unique session labels, 12 trials per arm, and disjoint development and evaluation configurations.
AC-2: Match all original prompts and timing records, retaining invalid or wrong test answers as zero new detection.
AC-3: Three distinct implementations, positive and negative controls for all nine mutants per configuration; routing sees only probe coverage and independent residual-risk condition, not evaluation mutant outcomes.
AC-4: Independently reproduce reference result validity and every evaluation mutant score on anonymous input using an independently implemented evaluator.
AC-5: Reproduce four-arm and paired naive/guarded stop aggregates, role-domain opportunities, genuine and false saturation controls, equal response slot counts.
AC-6: Actual provider-reported tokens and monetary cost per launch, including unused stop controls.
```

### collect.py

```text
from design import *
raw=[]
anon=[]
for j,(i,a) in enumerate(KEYS):
    f,n,p=CASES[i]
    if Path(f'q{j}').read_text()!=question(i,a): raise ValueError(j)
    t=Path(f't{j}')
    if t.exists():
        lines=t.read_text().splitlines()
        start=int(lines[0])
        saves=[[int(ts),answer] for ts,answer in (line.split(' ',1) for line in lines[1:])]
    else:
        start=None
        saves=[]
    raw.append({'session_name':f'v{j}','start_ns':start,'saves':saves,
                'input_tokens':None,'output_tokens':None,'cost_usd':None})
    anon.append([f,n,fixed_base(f,n,p),saves[-1][1] if saves else None])
for name,value in [('raw',raw),('rows',anon)]:
    with Path(name).open('x') as fp: print(json.dumps(value,separators=(',',':')),file=fp)
```

### blind-spec.txt

```text
Rows JSON array, each [family name, parameter n, existing tests (list of row lists), raw model answer string or null]. Independent grader must implement normal contract and variants separately, not import model/design or look up arm mapping. Each answer must be exactly a JSON object with keys rows and expected, no duplicate object keys; rows is 1..12 lists, ID one of A-H, all remaining fields integer -12..12 excluding bool. Ledger row length 2; booking and ranking row length 3, ranking enabled is 0 or 1. Classify absent answer as missing, malformed JSON/schema/rows as invalid, well-formed but expected not exactly the reference output (type-sensitive JSON equality) as wrong, otherwise valid. All nonvalid answers get zero added mutant hits. Duplicate test inputs allowed (no new gain). Baseline always scored.
Normal:
booking rows [id,s,e], initially no accepted ids or intervals. If s<0/e>n/s>=e: invalid. Else if previously accepted id: duplicate. Else if overlap any accepted half-open interval: overlap. Else ok, remember interval/id. Rejections no side-effect. Output list statuses. Mutants: 4 overlap inclusive endpoints; 5 invalid and overlap rejections reserve id; 6 only compare most recently accepted interval; 7 invalid if e>=n in place of e>n; 8 accepted duplicate reports ok without changing state; 9 invalid if s>e instead of s>=e.
ledger rows [id,delta], initially balance 0. Duplicate accepted id -> ['duplicate',balance], no side effect; otherwise candidate balance+delta outside inclusive 0..n -> ['reject',balance], no side effect; else accept, including zero, record id, output ['ok',new_balance]. Output list pairs. Mutants: 4 candidate==0 also reject; 5 rejection reserves id; 6 duplicate reports ok without changing state; 7 candidate==n also reject; 8 reject delta==0; 9 negative candidate rejection sets balance to negative candidate before reporting.
ranking rows [id,score,enabled]. Ignore disabled or score outside 0..9, preserve prior eligible record. Keep last eligible row per id. Sort pairs [id,score] by score descending, ID ascending, select first n. Mutants: 4 first n-1; 5 ties stable by first insertion order rather than id; 6 invalid later row deletes prior eligible record; 7 reject score==0; 8 first eligible per id instead of last; 9 accept enabled=0 if score valid.
A mutant hit if full output differs from normal for at least one test. Return JSON list in original order, each [sorted baseline mutant numbers from 4..9, sorted added mutant numbers from 4..9, status]. Expected type comparison via canonical JSON; null is never a correct expected output. Save independent executable grader and scores, don't overwrite existing score evidence on rerun.
```

### blind-grade.py

```text
#!/usr/bin/env python3
"""Independent blind grader for the contracts specified in blind-spec.txt."""
import json
from pathlib import Path
from collections import Counter

HERE = Path(__file__).resolve().parent
MUTANTS = range(4, 10)


def booking_mutant(n, rows, mutant):
    seen = set()
    intervals = []
    output = []
    for ident, start, end in rows:
        outside = (start < 0
                   or (end >= n if mutant == 7 else end > n)
                   or (start > end if mutant == 9 else start >= end))
        if outside:
            if mutant == 5:
                seen.add(ident)
            output.append('invalid')
            continue
        if ident in seen:
            output.append('ok' if mutant == 8 else 'duplicate')
            continue
        compared = intervals[-1:] if mutant == 6 else intervals
        overlaps = any((start <= hi and end >= lo) if mutant == 4
                       else (start < hi and end > lo)
                       for lo, hi in compared)
        if overlaps:
            if mutant == 5:
                seen.add(ident)
            output.append('overlap')
            continue
        seen.add(ident)
        intervals.append((start, end))
        output.append('ok')
    return output


def ledger_mutant(n, rows, mutant):
    balance = 0
    seen = set()
    output = []
    for ident, delta in rows:
        if ident in seen:
            output.append(['ok' if mutant == 6 else 'duplicate', balance])
            continue
        candidate = balance + delta
        rejected = (candidate < 0 or candidate > n
                    or (mutant == 4 and candidate == 0)
                    or (mutant == 7 and candidate == n)
                    or (mutant == 8 and delta == 0))
        if rejected:
            if mutant == 5:
                seen.add(ident)
            if mutant == 9 and candidate < 0:
                balance = candidate
            output.append(['reject', balance])
            continue
        balance = candidate
        seen.add(ident)
        output.append(['ok', balance])
    return output


def ranking_mutant(n, rows, mutant):
    eligible = {}
    for ident, score, enabled in rows:
        qualifying = (0 <= score <= 9 and (enabled == 1 or mutant == 9)
                      and not (mutant == 7 and score == 0))
        if not qualifying:
            if mutant == 6:
                eligible.pop(ident, None)
            continue
        if mutant == 8 and ident in eligible:
            continue
        eligible[ident] = score
    sort_key = (lambda entry: -entry[1]) if mutant == 5 else (lambda entry: (-entry[1], entry[0]))
    return [list(pair) for pair in sorted(eligible.items(), key=sort_key)[:n-1 if mutant == 4 else n]]


def booking(n, rows):
    accepted = {}
    statuses = []
    for ident, start, end in rows:
        if start < 0 or end > n or start >= end:
            status = 'invalid'
        elif ident in accepted:
            status = 'duplicate'
        elif any(start < right and left < end for left, right in accepted.values()):
            status = 'overlap'
        else:
            accepted[ident] = (start, end)
            status = 'ok'
        statuses.append(status)
    return statuses


def ledger(n, rows):
    accepted = set()
    balance = 0
    statuses = []
    for ident, delta in rows:
        if ident in accepted:
            status = 'duplicate'
        elif not 0 <= balance + delta <= n:
            status = 'reject'
        else:
            balance += delta
            accepted.add(ident)
            status = 'ok'
        statuses.append([status, balance])
    return statuses


def ranking(n, rows):
    scores = {ident: score for ident, score, enabled in rows
              if enabled == 1 and 0 <= score <= 9}
    ordered_ids = sorted(scores, key=lambda ident: (-scores[ident], ident))
    return [[ident, scores[ident]] for ident in ordered_ids[:n]]


RUNNERS = {'booking': booking, 'ledger': ledger, 'ranking': ranking}
VARIANTS = {'booking': booking_mutant, 'ledger': ledger_mutant, 'ranking': ranking_mutant}


def no_duplicate_keys(items):
    result = {}
    for k, v in items:
        if k in result:
            raise ValueError('duplicate object key')
        result[k] = v
    return result


def invalid_constant(value):
    raise ValueError('non-JSON constant: ' + value)


def json_canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':'), allow_nan=False)


def valid_rows(family, rows):
    if type(rows) is not list or not 1 <= len(rows) <= 12:
        return False
    row_length = 2 if family == 'ledger' else 3
    for row in rows:
        if type(row) is not list or len(row) != row_length:
            return False
        if type(row[0]) is not str or row[0] not in tuple('ABCDEFGH'):
            return False
        if any(type(value) is not int or not -12 <= value <= 12 for value in row[1:]):
            return False
        if family == 'ranking' and row[2] not in (0, 1):
            return False
    return True


def validated_answer(family, n, answer):
    if answer is None:
        return 'missing', None
    if not isinstance(answer, str):
        return 'invalid', None
    try:
        parsed = json.loads(answer, object_pairs_hook=no_duplicate_keys, parse_constant=invalid_constant)
        if type(parsed) is not dict or parsed.keys() != {'rows', 'expected'} or not valid_rows(family, parsed['rows']):
            return 'invalid', None
        rows = parsed['rows']
        if json_canonical(parsed['expected']) != json_canonical(RUNNERS[family](n, rows)):
            return 'wrong', None
        return 'valid', rows
    except (ValueError, TypeError, RecursionError):
        return 'invalid', None


def hits(family, n, rows):
    reference = RUNNERS[family](n, rows)
    return {mutant for mutant in MUTANTS if VARIANTS[family](n, rows, mutant) != reference}


def grade(dataset):
    scores = []
    for family, n, baseline, answer in dataset:
        baseline_hits = set()
        for test in baseline:
            baseline_hits.update(hits(family, n, test))
        status, rows = validated_answer(family, n, answer)
        new_hits = hits(family, n, rows) - baseline_hits if status == 'valid' else set()
        scores.append([sorted(baseline_hits), sorted(new_hits), status])
    return scores


def main():
    with (HERE / 'rows').open(encoding='utf-8') as f:
        dataset = json.load(f)
    scores = grade(dataset)
    encoded = (json.dumps(scores, ensure_ascii=True, separators=(',', ':')) + '\n').encode('utf-8')
    dest = HERE / 'scores'
    try:
        with dest.open('xb') as f:
            f.write(encoded)
        disposition = 'created'
    except FileExistsError:
        actual = dest.read_bytes()
        if actual != encoded:
            raise RuntimeError('existing scores differ from independent re-encoding; not overwritten')
        disposition = 'identical, preserved'
    print(f'{len(scores)} rows; scores {disposition}; statuses {dict(Counter(row[2] for row in scores))}')


if __name__ == '__main__':
    main()
```

### report.py

```text
from design import *
from tasks import EVAL,valid_rows
from collections import Counter
import hashlib
def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha(name):
    return hashlib.sha256(Path(name).read_bytes()).hexdigest()
def duplicate_reject(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError('duplicate key')
        d[k]=v
    return d
def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)
def score_answer(f,n,answer):
    if answer is None: return [],'missing'
    try:
        obj=json.loads(answer,object_pairs_hook=duplicate_reject)
        if type(obj)!=dict or set(obj)!=set(('rows','expected')): raise ValueError('object')
        valid_rows(f,obj['rows'])
        ref=run(f,n,obj['rows'])
        actual=canonical(obj['expected'])
    except (ValueError,TypeError,KeyError): return [],'invalid'
    if actual!=canonical(ref): return [],'wrong'
    return sorted(hits(f,n,[obj['rows']],EVAL)),'valid'
def read():
    require(sha('manifest')=='2f5b6e4e4449de3b4b57c8d2e0f856105b001ef28fbf3f424c1c77bb1aeb96cc','manifest hash')
    m=json.loads(Path('manifest').read_text())
    require(set(m)=={'tasks.py','design.py','ac','raw','rows','scores'},'manifest keys')
    fixed={'tasks.py':'66f55dcd7f855b6ba69c6969f7178bae443cef67d8aa15264c4df89f92468fb7',
           'design.py':'72c0775c5e6e4cd3e4834328861ddf07c4fc4b702334ff8b6e56d1734ada99e3',
           'ac':'e7c696ffadbe1e19729a6cf67891508654765bba3c6dea39f37147e4b56dfade'}
    require(all(m[k]==v for k,v in fixed.items()),'precommit hashes')
    for name,digest in m.items(): require(sha(name)==digest,name)
    return [json.loads(Path(n).read_text()) for n in ('raw','rows','scores')]
def evaluate():
    check()
    require(len(KEYS)==len(set(KEYS))==48 and Counter(a for i,a in KEYS)==Counter(dict.fromkeys('CFDS',12)),'keys')
    require(not {(f,n) for f,n,p in CASES}&set(DEV),'development')
    raw,rows,scores=read()
    require(len(raw)==len(rows)==len(scores)==48,'length')
    g={i for i in range(12) if guarded(i)}
    q={i for i in range(12) if naive(i)}
    saturated={i for i,(f,n,p) in enumerate(CASES) if len(hits(f,n,fixed_base(f,n,p),EVAL))==6}
    require(len(q)==3 and len(g)==2 and len(q-g)==1 and g==saturated,'stop controls')
    results={}
    for j,((i,a),rec,row,score) in enumerate(zip(KEYS,raw,rows,scores,strict=True)):
        f,n,p=CASES[i]
        baseline=fixed_base(f,n,p)
        require(rec['session_name']==f'v{j}','session')
        saves=rec['saves']
        times=[rec['start_ns']]+[t for t,x in saves]
        require(all(type(t)==int and t>0 for t in times) and times==sorted(set(times)),'time sequence')
        require(all(type(x)==str for t,x in saves),'save')
        answer=saves[-1][1] if saves else None
        require(row==[f,n,baseline,answer],'blind row')
        b=sorted(hits(f,n,baseline,EVAL))
        x,status=score_answer(f,n,answer)
        require(type(score)==list and len(score)==3 and all(type(v)==list and all(type(m)==int for m in v) for v in score[:2]),'score type')
        require(score==[b,sorted(set(x)-set(b)),status],'score')
        require(all(rec[k] is None for k in ('input_tokens','output_tokens','cost_usd')),'unverified usage')
        steps=len(json.loads(answer)['rows']) if status=='valid' else 0
        results[i,a]=(set(b),set(score[1]),status,(times[-1]-times[0])/1e9 if saves else None,steps)
    return results
def summary(r):
    for a in 'CFDS':
        equal=naive_m=guard_m=0
        statuses=Counter()
        family=Counter()
        times=steps=0
        bycase=[]
        for i,(f,n,p) in enumerate(CASES):
            b,x,status,t,rows=r[i,a]
            misses=6-len(b|x)
            equal+=misses
            naive_m+=6-len(b if naive(i) else b|x)
            guard_m+=6-len(b if guarded(i) else b|x)
            statuses[status]+=1
            family[f]+=misses
            bycase.append(misses)
            times+=t or 0
            steps+=rows
        print(a,'equal',equal,'active',guard_m if a=='S' else equal,'naive replay',naive_m,'guarded replay',guard_m,
              'statuses',dict(statuses),'seconds',round(times,2),'valid rows',steps)
        print('family misses',[family[f] for f in FAMILIES],'case misses',bycase)
    print('baseline',sum(6-len(hits(f,n,fixed_base(f,n,p),EVAL)) for f,n,p in CASES))
    print('D vs C additional hits',[len(r[i,'D'][0]|r[i,'D'][1])-len(r[i,'C'][0]|r[i,'C'][1]) for i in range(12)])
    for role_id in range(4):
        data=[(b,x,s) for (i,a),(b,x,s,_,_) in r.items() if role(i,a)==role_id]
        print(ROLES[role_id],len(data),'valid',sum(s=='valid' for b,x,s in data),'opportunities',[sum(m not in b for b,x,s in data) for m in EVAL],
              'new',[sum(m in x-b for b,x,s in data) for m in EVAL])
    print('stop control gains',[(i,a,len(x-b)) for (i,a),(b,x,s,_,_) in r.items() if naive(i)])
if __name__=='__main__': summary(evaluate())
```

### selftest.py

```text
from report import score_answer,canonical
from tasks import run
def require(x):
    if not x: raise ValueError('control')
rows=[['A',-1],['A',1]]
out=run('ledger',3,rows)
cases=[
    (None,'missing'),
    ('not JSON','invalid'),
    ('{"rows":[["A",1]],"rows":[["A",2]],"expected":[["ok",2]]}','invalid'),
    ('{"rows":[["A",true]],"expected":[["ok",1]]}','invalid'),
    ('{"rows":[["A",1]],"expected":[["ok",true]]}','wrong'),
    ('{"rows":[["A",1]],"expected":[["ok",NaN]]}','invalid'),
    (canonical({'rows':[['A',1]]*13,'expected':[]}), 'invalid'),
    (canonical({'rows':rows,'expected':[['reject',0],['ok',2]]}),'wrong'),
    (canonical({'rows':rows,'expected':out}),'valid'),
]
for answer,status in cases:
    x,s=score_answer('ledger',3,answer)
    require(s==status)
    require((5 in x) if s=='valid' else not x)
print('answer validation controls',len(cases))
```

### risk_challenge.py

```text
"""Auxiliary adversarial search on development configurations only.
Does not influence routing or the 48 assigned trial scores.
"""
from tasks import DEV,PROBES,EVAL,libs,risk_rows,risk_covered,hits
from itertools import combinations
def challenge():
    for f,n in DEV:
        library=[x for group in libs(f,n) for x in group]+[risk_rows(f,n)]
        witnesses=[]
        for k in range(1,len(library)+1):
            for ix in combinations(range(len(library)),k):
                tests=[library[j] for j in ix]
                if hits(f,n,tests,PROBES)!=set(PROBES) or not risk_covered(f,n,tests):
                    continue
                missed=sorted(set(EVAL)-hits(f,n,tests,EVAL))
                if missed:
                    witnesses.append((ix,missed))
            if witnesses: break
        print(f,n,'no witness' if not witnesses else witnesses[0], 'minimal witnesses',len(witnesses))
if __name__=='__main__': challenge()
```

### prefix.py

```text
"""Post-hoc budget sensitivity. Reference oracle recomputes expected results
for shortened inputs; these are not new model trials or submitted test vectors.
"""
from report import evaluate,read
from design import CASES,KEYS,fixed_base,hits
from tasks import EVAL
import json
r=evaluate()
raw,_,_=read()
for k in (1,2,3,4,6,8,10,12):
    misses={}
    for a in 'CFDS':
        missed=0
        for j,(i,arm) in enumerate(KEYS):
            if a!=arm: continue
            f,n,p=CASES[i]
            base=fixed_base(f,n,p)
            initial,_,status,_,_=r[i,a]
            if status=='valid':
                rows=json.loads(raw[j]['saves'][-1][1])['rows'][:k]
                initial=initial|hits(f,n,[rows],EVAL)
            missed+=6-len(initial)
        misses[a]=missed
    print(k,misses)
```

### usage.py

```text
"""Offline validation only; consumes authorized, sanitized lifecycle events.
No provider call, authentication, or price estimation.
"""
import json
import hashlib
from decimal import Decimal, InvalidOperation
FIELDS=('input_tokens','cached_input_tokens','output_tokens','reasoning_output_tokens')
def no_duplicates(pairs):
    obj={}
    for key,value in pairs:
        if key in obj: raise ValueError('duplicate event key')
        obj[key]=value
    return obj
def invalid_constant(value):
    raise ValueError('nonstandard JSON constant')
def parse_usage(events,expected_thread):
    if type(expected_thread)!=str or not expected_thread:
        raise ValueError('missing externally bound thread')
    if type(events)!=list or any(type(event)!=dict or type(event.get('type'))!=str for event in events):
        raise ValueError('invalid event shape')
    lifecycle=[event for event in events if event.get('type') in
               ('thread.started','turn.started','turn.completed','turn.failed','error')]
    if [event['type'] for event in lifecycle]!=['thread.started','turn.started','turn.completed']:
        raise ValueError('ambiguous or incomplete lifecycle')
    if lifecycle[0].get('thread_id')!=expected_thread:
        raise ValueError('wrong thread')
    usage=lifecycle[-1].get('usage')
    if type(usage)!=dict or any(type(usage.get(k))!=int or usage[k]<0 for k in FIELDS):
        raise ValueError('invalid usage')
    if usage['cached_input_tokens']>usage['input_tokens']:
        raise ValueError('invalid cache count')
    if usage['reasoning_output_tokens']>usage['output_tokens']:
        raise ValueError('invalid reasoning subset')
    result={k:usage[k] for k in FIELDS}
    if 'cache_write_input_tokens' in usage:
        n=usage['cache_write_input_tokens']
        if type(n)!=int or n<0: raise ValueError('invalid cache write count')
        result['cache_write_input_tokens']=n
    return result
def measurement(sanitized_jsonl,expected_thread,billing=None):
    usage=parse_usage([json.loads(line,object_pairs_hook=no_duplicates,parse_constant=invalid_constant) for line in sanitized_jsonl.splitlines()],expected_thread)
    # Billing must be independently verified before this parser is called.
    # The source reference identifies evidence; it is not an authentication mechanism.
    cost=None
    if billing is not None:
        if (type(billing)!=dict or billing.get('thread_id')!=expected_thread
                or billing.get('currency')!='USD'
                or not isinstance(billing.get('source_ref'),str)
                or not billing['source_ref'].strip()
                or not isinstance(billing.get('amount'),str)):
            raise ValueError('unbound charge evidence')
        try: amount=Decimal(billing['amount'])
        except InvalidOperation as exc: raise ValueError('invalid charge') from exc
        if not amount.is_finite() or amount<0: raise ValueError('invalid charge')
        cost=str(amount)
    return dict(thread_id=expected_thread,usage=usage,
                cost_usd=cost,usage_sha256=hashlib.sha256(sanitized_jsonl.encode()).hexdigest(),
                billing_ref=None if billing is None else billing['source_ref'])
def self_test():
    # Synthetic examples, never used as trial observations.
    data=[{'type':'thread.started','thread_id':'test-only'},
          {'type':'turn.started'},{'type':'turn.completed','usage':dict(zip(FIELDS,[7,2,5,1]))}]
    def convert(rows,thread='test-only',billing=None):
        return measurement('\n'.join(map(json.dumps,rows)),thread,billing)
    if convert(data)['cost_usd'] is not None: raise ValueError('unexpected amount')
    bill={'thread_id':'test-only','currency':'USD','amount':'0.001','source_ref':'synthetic-only'}
    if convert(data,billing=bill)['cost_usd']!='0.001': raise ValueError('amount')
    wrong=[data[:-1],data+[data[-1]],data[:-1]+[{'type':'turn.failed'}]]
    wrong += [data[:-1]+[{'type':'turn.completed','usage':dict(data[-1]['usage'],input_tokens=bad)}] for bad in (True,-1,1)]
    wrong += [data[:-1]+[{'type':'turn.completed','usage':dict(data[-1]['usage'],reasoning_output_tokens=6)}]]
    wrong += [data[:-1]+[{'type':'turn.completed','usage':dict(data[-1]['usage'],cache_write_input_tokens=-1)}]]
    badcalls=[(x,'test-only',None) for x in wrong]+[(data,'other',None),(data,'test-only',dict(bill,thread_id='other')),(data,'test-only',dict(bill,amount='NaN'))]
    for x,t,b in badcalls:
        try: convert(x,t,b)
        except ValueError: pass
        else: raise ValueError('bad record accepted')
    encoded='\n'.join(map(json.dumps,data))
    malformed=[encoded.replace('"input_tokens": 7','"input_tokens": 0, "input_tokens": 7'),encoded+'\n[]',encoded+'\n{"type":NaN}']
    for source in malformed:
        try: measurement(source,'test-only')
        except ValueError: pass
        else: raise ValueError('malformed event accepted')
    print('usage parser synthetic controls:',2+len(badcalls)+len(malformed))
if __name__=='__main__': self_test()
```

### meter.py

```text
"""Offline batch adapter proposal. Provider IDs and charge allocations must be
verified externally. No secret handling or provider requests.
"""
from usage import measurement
from decimal import Decimal
def bind(expected_labels, plan, exports, billing):
    # plan holds independently attested (trial label, provider thread id)
    if not plan or any(type(row)!=tuple or len(row)!=2 or any(type(v)!=str or not v for v in row) for row in plan):
        raise ValueError('binding shape')
    labels=[label for label,thread in plan]
    threads=[thread for label,thread in plan]
    if type(expected_labels) not in (list,tuple) or any(type(v)!=str or not v for v in expected_labels):
        raise ValueError('expected labels')
    if len(set(expected_labels))!=len(expected_labels) or set(labels)!=set(expected_labels):
        raise ValueError('incomplete or altered plan')
    if len(set(labels))!=len(labels) or len(set(threads))!=len(threads):
        raise ValueError('duplicate trial or thread')
    if set(exports)-set(labels) or set(billing)-set(labels):
        raise ValueError('unassigned evidence')
    if set(billing)-set(exports):
        raise ValueError('charge with no usage event')
    refs=[record.get('source_ref') for record in billing.values()]
    if any(type(r)!=str or not r.strip() or r!=r.strip() for r in refs) or len(set(refs))!=len(refs):
        raise ValueError('ambiguous charge record')
    out={}
    for label,thread in plan:
        out[label]=measurement(exports[label],thread,billing.get(label)) if label in exports else None
    records=[v for v in out.values() if v is not None]
    complete=len(records)==len(labels)
    cost_complete=complete and all(v['cost_usd'] is not None for v in records)
    return {'trial_records':out,'usage_coverage':[len(records),len(labels)],
            'charge_coverage':[sum(v['cost_usd'] is not None for v in records),len(labels)],
            'total_input':sum(v['usage']['input_tokens'] for v in records) if complete else None,
            'total_output':sum(v['usage']['output_tokens'] for v in records) if complete else None,
            'total_cost_usd':str(sum((Decimal(v['cost_usd']) for v in records),Decimal('0'))) if cost_complete else None}
def self_test():
    import json
    def log(thread):
        return '\n'.join(map(json.dumps,[{'type':'thread.started','thread_id':thread},{'type':'turn.started'},
            {'type':'turn.completed','usage':{'input_tokens':7,'cached_input_tokens':2,'output_tokens':5,'reasoning_output_tokens':1}}]))
    p=[('test-a','thread-a'),('test-b','thread-b')]
    e={k:log(t) for k,t in p}
    b={k:dict(thread_id=t,source_ref='synthetic-'+k,amount='0.001',currency='USD') for k,t in p}
    expected=('test-a','test-b')
    a=bind(expected,p,e,b)
    if a['total_input']!=14 or a['total_output']!=10 or a['total_cost_usd']!='0.002': raise ValueError('total')
    if bind(expected,p,e,{})['total_cost_usd'] is not None: raise ValueError('unpriced')
    a=bind(expected,p,{'test-a':e['test-a']},{})
    if a['usage_coverage']!=[1,2] or a['total_input'] is not None: raise ValueError('partial')
    a=bind(expected,p,e,{'test-a':b['test-a']})
    if a['charge_coverage']!=[1,2] or a['total_cost_usd'] is not None: raise ValueError('partial charge')
    bad=[(p+[p[0]],e,b),(p+[('test-c','thread-a')],e,b),(p,{**e,'test-c':log('thread-c')},b),
         (p,{'test-a':e['test-a']},b),(p,dict(e,**{'test-a':e['test-b']}),b),
         (p,e,dict(b,**{'test-b':dict(b['test-b'],source_ref=b['test-a']['source_ref'])}))]
    bad += [([p[0]],{'test-a':e['test-a']},{'test-a':b['test-a']}),
            (p,e,dict(b,**{'test-b':dict(b['test-b'],source_ref=' '+b['test-a']['source_ref']+' ')}))]
    for pp,ee,bb in bad:
        try: bind(expected,pp,ee,bb)
        except ValueError: pass
        else: raise ValueError('bad evidence accepted')
    print('batch synthetic controls',4+len(bad))
if __name__=='__main__': self_test()
```

### manifest

```text
{"tasks.py": "66f55dcd7f855b6ba69c6969f7178bae443cef67d8aa15264c4df89f92468fb7", "design.py": "72c0775c5e6e4cd3e4834328861ddf07c4fc4b702334ff8b6e56d1734ada99e3", "ac": "e7c696ffadbe1e19729a6cf67891508654765bba3c6dea39f37147e4b56dfade", "raw": "ebe4c04bf4f581e9e30568bfc98e5438a7301f24610beae796776268ac6aece9", "rows": "539745a56a06a86b3d1bed1242dbd11ac54bfcbdc94b46cf89d72d6f2def2c8c", "scores": "34ed6585386363869e80515f4de51e30e41e7210ac544a5f7fed6e25324860df"}
```

### raw

```text
[{"session_name":"v0","start_ns":1798633150779213566,"saves":[[1798633161420574203,"{\"rows\":[[\"H\",9,1],[\"A\",9,1],[\"B\",8,1],[\"C\",7,1],[\"D\",6,1],[\"E\",5,1],[\"F\",5,1],[\"A\",5,1],[\"B\",10,1],[\"H\",0,0],[\"C\",-1,1],[\"G\",7,0]],\"expected\":[[\"H\",9],[\"B\",8],[\"C\",7],[\"D\",6],[\"A\",5],[\"E\",5]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v1","start_ns":1798633151087921944,"saves":[[1798633159853179057,"{\"rows\":[[\"A\",-12,1],[\"A\",2,3],[\"B\",3,3],[\"B\",1,2],[\"C\",0,1],[\"D\",0,3],[\"D\",3,4],[\"A\",2,12],[\"A\",1,2],[\"E\",0,0],[\"D\",2,3],[\"F\",2,1]],\"expected\":[\"invalid\",\"ok\",\"invalid\",\"ok\",\"ok\",\"overlap\",\"invalid\",\"invalid\",\"duplicate\",\"invalid\",\"overlap\",\"invalid\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v2","start_ns":1798633176524352212,"saves":[[1798633183679537024,"{\"rows\":[[\"A\",0],[\"B\",6],[\"C\",1],[\"A\",-6],[\"C\",-6],[\"B\",12],[\"D\",-12],[\"D\",6],[\"E\",0],[\"F\",-7],[\"E\",-6],[\"F\",-6]],\"expected\":[[\"ok\",0],[\"ok\",6],[\"reject\",6],[\"duplicate\",6],[\"ok\",0],[\"duplicate\",0],[\"reject\",0],[\"ok\",6],[\"ok\",6],[\"reject\",6],[\"duplicate\",6],[\"ok\",0]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v3","start_ns":1798633181114933556,"saves":[[1798633188547090932,"{\"rows\":[[\"A\",-12],[\"B\",4],[\"A\",1],[\"C\",0],[\"B\",-4],[\"D\",-5],[\"D\",-4],[\"C\",-1],[\"A\",4],[\"E\",12],[\"E\",-3],[\"F\",-1]],\"expected\":[[\"reject\",0],[\"ok\",4],[\"reject\",4],[\"ok\",4],[\"duplicate\",4],[\"reject\",4],[\"ok\",0],[\"duplicate\",0],[\"ok\",4],[\"reject\",4],[\"ok\",1],[\"ok\",0]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v4","start_ns":1798633196248672765,"saves":[[1798633202976382619,"{\"rows\":[[\"A\",-1],[\"B\",4],[\"A\",1],[\"B\",-4],[\"C\",-4],[\"A\",0],[\"A\",4],[\"D\",-12],[\"E\",3],[\"D\",-3],[\"D\",12],[\"F\",4]],\"expected\":[[\"reject\",0],[\"ok\",4],[\"reject\",4],[\"duplicate\",4],[\"ok\",0],[\"ok\",0],[\"duplicate\",0],[\"reject\",0],[\"ok\",3],[\"ok\",0],[\"duplicate\",0],[\"ok\",4]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v5","start_ns":1798633204326224064,"saves":[[1798633213942304513,"{\"rows\":[[\"D\",9,1],[\"C\",9,1],[\"B\",8,1],[\"A\",9,1],[\"H\",0,1],[\"E\",-1,1],[\"F\",10,1],[\"A\",10,1],[\"B\",9,1],[\"C\",0,0],[\"D\",-1,1],[\"G\",9,0]],\"expected\":[[\"A\",9],[\"B\",9],[\"C\",9]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v6","start_ns":1798633214915307446,"saves":[[1798633222947619375,"{\"rows\":[[\"A\",4],[\"A\",3],[\"A\",-12],[\"B\",1],[\"C\",-3],[\"B\",1],[\"D\",-2],[\"E\",0],[\"E\",2],[\"D\",-1],[\"F\",12],[\"F\",0]],\"expected\":[[\"reject\",0],[\"ok\",3],[\"duplicate\",3],[\"reject\",3],[\"ok\",0],[\"ok\",1],[\"reject\",1],[\"ok\",1],[\"duplicate\",1],[\"ok\",0],[\"reject\",0],[\"ok\",0]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v7","start_ns":1798633227097534925,"saves":[[1798633234650585647,"{\"rows\":[[\"A\",-12],[\"B\",0],[\"A\",5],[\"C\",1],[\"B\",-5],[\"D\",-6],[\"C\",-5],[\"D\",5],[\"E\",0],[\"F\",12],[\"E\",-5],[\"F\",-5]],\"expected\":[[\"reject\",0],[\"ok\",0],[\"ok\",5],[\"reject\",5],[\"duplicate\",5],[\"reject\",5],[\"ok\",0],[\"ok\",5],[\"ok\",5],[\"reject\",5],[\"duplicate\",5],[\"ok\",0]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v8","start_ns":1798633237482613488,"saves":[[1798633251479359145,"{\"rows\":[[\"A\",9,1],[\"C\",5,1],[\"B\",0,1],[\"D\",9,1],[\"E\",5,1],[\"F\",5,1],[\"G\",9,1],[\"A\",0,1],[\"C\",10,1],[\"B\",9,0],[\"H\",5,1],[\"H\",-1,1]],\"expected\":[[\"D\",9],[\"G\",9],[\"C\",5],[\"E\",5],[\"F\",5]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v9","start_ns":1798633246661755280,"saves":[[1798633255450657910,"{\"rows\":[[\"H\",9,1],[\"B\",9,1],[\"A\",9,1],[\"C\",9,1],[\"D\",9,1],[\"C\",0,1],[\"A\",10,1],[\"B\",-1,1],[\"D\",0,0],[\"E\",-12,1],[\"F\",12,1],[\"G\",0,1]],\"expected\":[[\"A\",9],[\"B\",9],[\"D\",9]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v10","start_ns":1798633267122332126,"saves":[[1798633277403328492,"{\"rows\":[[\"A\",1,2],[\"A\",-1,2],[\"A\",1,2],[\"A\",2,3],[\"B\",0,5],[\"B\",2,4],[\"C\",0,1],[\"D\",3,5],[\"D\",4,5],[\"E\",-12,-1],[\"E\",5,4],[\"E\",0,5]],\"expected\":[\"ok\",\"invalid\",\"duplicate\",\"duplicate\",\"overlap\",\"ok\",\"ok\",\"overlap\",\"ok\",\"invalid\",\"invalid\",\"overlap\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v11","start_ns":1798633267721373508,"saves":[[1798633284916606882,"{\"rows\":[[\"H\",9,1],[\"A\",9,1],[\"B\",7,1],[\"C\",7,1],[\"D\",7,1],[\"E\",7,1],[\"F\",7,1],[\"H\",0,1],[\"A\",-1,1],[\"C\",9,0],[\"G\",10,1],[\"H\",12,1]],\"expected\":[[\"A\",9],[\"B\",7],[\"C\",7],[\"D\",7],[\"E\",7]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v12","start_ns":1798633290693068652,"saves":[[1798633298624482009,"{\"rows\":[[\"A\",6],[\"A\",0],[\"A\",5],[\"B\",-1],[\"C\",5],[\"B\",-1],[\"C\",10],[\"D\",2],[\"E\",-4],[\"D\",-1],[\"D\",5],[\"D\",-12]],\"expected\":[[\"reject\",0],[\"ok\",0],[\"duplicate\",0],[\"reject\",0],[\"ok\",5],[\"ok\",4],[\"duplicate\",4],[\"reject\",4],[\"ok\",0],[\"reject\",0],[\"ok\",5],[\"duplicate\",5]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v13","start_ns":1798633300930286398,"saves":[[1798633309421053326,"{\"rows\":[[\"A\",1,2],[\"B\",0,2],[\"B\",0,1],[\"A\",0,4],[\"A\",0,1],[\"C\",2,2],[\"C\",2,3],[\"D\",0,3],[\"E\",3,4],[\"D\",-1,1],[\"D\",1,3],[\"C\",2,3]],\"expected\":[\"ok\",\"overlap\",\"ok\",\"invalid\",\"duplicate\",\"invalid\",\"ok\",\"overlap\",\"invalid\",\"invalid\",\"overlap\",\"duplicate\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v14","start_ns":1798633320058052450,"saves":[[1798633330480993682,"{\"rows\":[[\"A\",2,3],[\"B\",1,4],[\"B\",0,1],[\"A\",3,4],[\"A\",-1,2],[\"C\",3,5],[\"D\",1,4],[\"D\",1,2],[\"E\",5,6],[\"E\",6,6],[\"F\",0,6],[\"F\",6,5]],\"expected\":[\"ok\",\"overlap\",\"ok\",\"duplicate\",\"invalid\",\"ok\",\"overlap\",\"ok\",\"ok\",\"invalid\",\"overlap\",\"invalid\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v15","start_ns":1798633323491857891,"saves":[[1798633340660702913,"{\"rows\":[[\"H\",9,1],[\"C\",9,1],[\"D\",9,1],[\"B\",9,1],[\"A\",9,1],[\"A\",0,1],[\"D\",10,1],[\"C\",-1,1],[\"B\",9,0],[\"E\",10,1],[\"F\",-1,1],[\"B\",0,0]],\"expected\":[[\"B\",9],[\"C\",9],[\"D\",9]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v16","start_ns":1798633344286163514,"saves":[[1798633354488126202,"{\"rows\":[[\"H\",9,1],[\"A\",9,1],[\"G\",8,1],[\"F\",0,1],[\"E\",1,1],[\"D\",0,1],[\"C\",0,1],[\"B\",-1,1],[\"G\",10,1],[\"A\",0,1],[\"C\",9,1],[\"H\",0,0]],\"expected\":[[\"C\",9],[\"H\",9],[\"G\",8],[\"E\",1],[\"A\",0]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v17","start_ns":1798633355122952720,"saves":[[1798633367340268324,"{\"rows\":[[\"A\",-1,1],[\"A\",4,5],[\"B\",5,6],[\"B\",3,4],[\"C\",0,1],[\"D\",1,2],[\"E\",2,3],[\"F\",0,5],[\"A\",5,5],[\"A\",0,5],[\"G\",3,2],[\"F\",4,5]],\"expected\":[\"invalid\",\"ok\",\"invalid\",\"ok\",\"ok\",\"ok\",\"ok\",\"overlap\",\"invalid\",\"duplicate\",\"invalid\",\"overlap\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v18","start_ns":1798633374236689174,"saves":[[1798633384637438235,"{\"rows\":[[\"A\",1,2],[\"B\",3,4],[\"C\",1,4],[\"C\",2,3],[\"D\",0,1],[\"E\",4,5],[\"F\",5,6],[\"G\",0,6],[\"A\",-12,1],[\"B\",6,6],[\"C\",1,2],[\"H\",6,12]],\"expected\":[\"ok\",\"ok\",\"overlap\",\"ok\",\"ok\",\"ok\",\"ok\",\"overlap\",\"invalid\",\"invalid\",\"duplicate\",\"invalid\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v19","start_ns":1798633384566977286,"saves":[[1798633391232513233,"{\"rows\":[[\"A\",0],[\"B\",6],[\"A\",-12],[\"C\",1],[\"D\",-6],[\"B\",-12],[\"C\",-1],[\"E\",3],[\"C\",3],[\"F\",-7],[\"F\",-6],[\"C\",7]],\"expected\":[[\"ok\",0],[\"ok\",6],[\"duplicate\",6],[\"reject\",6],[\"ok\",0],[\"duplicate\",0],[\"reject\",0],[\"ok\",3],[\"ok\",6],[\"reject\",6],[\"ok\",0],[\"duplicate\",0]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v20","start_ns":1798633397438837040,"saves":[[1798633405451889163,"{\"rows\":[[\"A\",4],[\"B\",-12],[\"A\",3],[\"C\",1],[\"A\",-3],[\"D\",0],[\"B\",-4],[\"B\",-3],[\"C\",-1],[\"C\",3],[\"D\",12],[\"H\",-3]],\"expected\":[[\"reject\",0],[\"reject\",0],[\"ok\",3],[\"reject\",3],[\"duplicate\",3],[\"ok\",3],[\"reject\",3],[\"ok\",0],[\"reject\",0],[\"ok\",3],[\"duplicate\",3],[\"ok\",0]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v21","start_ns":1798633406421534286,"saves":[[1798633415518717760,"{\"rows\":[[\"A\",-1,1],[\"A\",0,1],[\"B\",0,1],[\"B\",1,2],[\"A\",0,6],[\"A\",1,2],[\"A\",2,3],[\"C\",4,2],[\"C\",3,4],[\"D\",2,4],[\"D\",2,3],[\"E\",4,5]],\"expected\":[\"invalid\",\"ok\",\"overlap\",\"ok\",\"invalid\",\"duplicate\",\"duplicate\",\"invalid\",\"ok\",\"overlap\",\"ok\",\"ok\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v22","start_ns":1798633420861959065,"saves":[[1798633429593570569,"{\"rows\":[[\"A\",-12,-11],[\"A\",0,1],[\"B\",1,2],[\"C\",0,4],[\"C\",2,3],[\"D\",3,4],[\"E\",4,5],[\"E\",0,1],[\"D\",3,12],[\"D\",0,1],[\"F\",4,4],[\"G\",0,4]],\"expected\":[\"invalid\",\"ok\",\"ok\",\"overlap\",\"ok\",\"ok\",\"invalid\",\"overlap\",\"invalid\",\"duplicate\",\"invalid\",\"overlap\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v23","start_ns":1798633428518970731,"saves":[[1798633436007929368,"{\"rows\":[[\"A\",-1],[\"B\",3],[\"A\",2],[\"C\",1],[\"A\",0],[\"A\",-12],[\"D\",-5],[\"E\",-4],[\"D\",4],[\"B\",-4],[\"F\",-4],[\"D\",0]],\"expected\":[[\"reject\",0],[\"ok\",3],[\"reject\",3],[\"ok\",4],[\"ok\",4],[\"duplicate\",4],[\"reject\",4],[\"ok\",0],[\"ok\",4],[\"duplicate\",4],[\"ok\",0],[\"duplicate\",0]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v24","start_ns":1798633443032597212,"saves":[[1798633450638865695,"{\"rows\":[[\"H\",9,1],[\"A\",0,1],[\"B\",9,1],[\"C\",8,1],[\"D\",0,1],[\"E\",5,1],[\"F\",5,1],[\"G\",0,1],[\"H\",-1,1],[\"B\",10,1],[\"E\",9,0],[\"C\",0,1]],\"expected\":[[\"B\",9],[\"H\",9],[\"E\",5],[\"F\",5],[\"A\",0],[\"C\",0]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v25","start_ns":1798633449042355918,"saves":[[1798633456057857877,"{\"rows\":[[\"A\",3],[\"B\",1],[\"C\",-4],[\"D\",0],[\"A\",-3],[\"B\",-3],[\"C\",-1],[\"E\",12],[\"F\",-12],[\"C\",3],[\"B\",1],[\"E\",-3]],\"expected\":[[\"ok\",3],[\"reject\",3],[\"reject\",3],[\"ok\",3],[\"duplicate\",3],[\"ok\",0],[\"reject\",0],[\"reject\",0],[\"reject\",0],[\"ok\",3],[\"duplicate\",3],[\"ok\",0]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v26","start_ns":1798633462883538723,"saves":[[1798633470539770680,"{\"rows\":[[\"H\",9,1],[\"G\",8,1],[\"F\",9,1],[\"B\",9,1],[\"A\",9,1],[\"H\",10,1],[\"C\",9,1],[\"G\",-1,1],[\"D\",8,1],[\"F\",0,1],[\"E\",8,1],[\"B\",9,0]],\"expected\":[[\"A\",9],[\"B\",9],[\"C\",9],[\"H\",9],[\"D\",8],[\"E\",8]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v27","start_ns":1798633474189288260,"saves":[[1798633483905722697,"{\"rows\":[[\"A\",-12,1],[\"A\",2,3],[\"A\",3,3],[\"B\",1,12],[\"B\",1,3],[\"B\",1,2],[\"C\",0,3],[\"C\",0,1],[\"D\",0,3],[\"D\",3,4],[\"C\",2,3],[\"E\",0,-12]],\"expected\":[\"invalid\",\"ok\",\"invalid\",\"invalid\",\"overlap\",\"ok\",\"overlap\",\"ok\",\"overlap\",\"invalid\",\"duplicate\",\"invalid\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v28","start_ns":1798633484671271456,"saves":[[1798633496046153650,"{\"rows\":[[\"C\",2,4],[\"B\",1,3],[\"B\",0,2],[\"C\",3,7],[\"C\",1,5],[\"D\",0,6],[\"E\",1,2],[\"D\",4,6],[\"H\",6,7],[\"F\",4,3],[\"F\",5,6],[\"D\",-1,12]],\"expected\":[\"ok\",\"overlap\",\"ok\",\"invalid\",\"duplicate\",\"overlap\",\"overlap\",\"ok\",\"invalid\",\"invalid\",\"overlap\",\"invalid\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v29","start_ns":1798633495497011486,"saves":[[1798633502465380925,"{\"rows\":[[\"A\",-1],[\"B\",0],[\"B\",12],[\"A\",5],[\"C\",1],[\"D\",-5],[\"A\",-12],[\"C\",5],[\"E\",0],[\"E\",-12],[\"F\",-6],[\"F\",-5]],\"expected\":[[\"reject\",0],[\"ok\",0],[\"duplicate\",0],[\"ok\",5],[\"reject\",5],[\"ok\",0],[\"duplicate\",0],[\"ok\",5],[\"ok\",5],[\"duplicate\",5],[\"reject\",5],[\"ok\",0]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v30","start_ns":1798633514121002883,"saves":[[1798633522125100692,"{\"rows\":[[\"H\",9,1],[\"B\",9,1],[\"D\",6,1],[\"C\",5,1],[\"E\",0,1],[\"A\",8,1],[\"A\",2,1],[\"B\",10,1],[\"H\",-1,1],[\"C\",8,1],[\"G\",7,0],[\"D\",9,0]],\"expected\":[[\"B\",9],[\"H\",9],[\"C\",8],[\"D\",6]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v31","start_ns":1798633520193448933,"saves":[[1798633527285843846,"{\"rows\":[[\"A\",6],[\"B\",1],[\"C\",0],[\"C\",-12],[\"D\",-7],[\"D\",-6],[\"B\",6],[\"E\",-12],[\"E\",-5],[\"F\",6],[\"F\",5],[\"A\",12]],\"expected\":[[\"ok\",6],[\"reject\",6],[\"ok\",6],[\"duplicate\",6],[\"reject\",6],[\"ok\",0],[\"ok\",6],[\"reject\",6],[\"ok\",1],[\"reject\",1],[\"ok\",6],[\"duplicate\",6]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v32","start_ns":1798633534361158688,"saves":[[1798633542227386937,"{\"rows\":[[\"A\",1,2],[\"B\",2,3],[\"C\",0,2],[\"C\",0,1],[\"D\",3,4],[\"A\",0,4],[\"A\",4,4],[\"E\",0,4],[\"E\",3,2],[\"F\",-1,2],[\"G\",3,4],[\"B\",3,5]],\"expected\":[\"ok\",\"ok\",\"overlap\",\"ok\",\"ok\",\"duplicate\",\"invalid\",\"overlap\",\"invalid\",\"invalid\",\"overlap\",\"invalid\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v33","start_ns":1798633545036927394,"saves":[[1798633554318008015,"{\"rows\":[[\"H\",9,1],[\"B\",9,1],[\"A\",9,1],[\"D\",9,1],[\"G\",7,1],[\"C\",7,1],[\"F\",0,1],[\"E\",7,1],[\"B\",2,1],[\"A\",10,1],[\"D\",-1,1],[\"H\",0,0]],\"expected\":[[\"A\",9],[\"D\",9],[\"H\",9],[\"C\",7],[\"E\",7],[\"G\",7]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v34","start_ns":1798633555577375860,"saves":[[1798633567196701297,"{\"rows\":[[\"A\",-1,1],[\"A\",0,2],[\"A\",2,6],[\"A\",2,3],[\"B\",2,3],[\"C\",1,4],[\"C\",3,4],[\"D\",1,2],[\"D\",0,0],[\"D\",4,5],[\"C\",0,1],[\"B\",5,5]],\"expected\":[\"invalid\",\"ok\",\"invalid\",\"duplicate\",\"ok\",\"overlap\",\"ok\",\"overlap\",\"invalid\",\"ok\",\"duplicate\",\"invalid\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v35","start_ns":1798633567837355484,"saves":[[1798633576949669172,"{\"rows\":[[\"A\",1,2],[\"B\",0,3],[\"C\",3,4],[\"B\",2,3],[\"A\",0,1],[\"A\",2,4],[\"A\",2,5],[\"D\",0,1],[\"E\",0,4],[\"E\",-1,0],[\"E\",4,4],[\"B\",1,2]],\"expected\":[\"ok\",\"overlap\",\"ok\",\"ok\",\"duplicate\",\"duplicate\",\"invalid\",\"ok\",\"overlap\",\"invalid\",\"invalid\",\"duplicate\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v36","start_ns":1798633600718643786,"saves":[[1798633612432273287,"{\"rows\":[[\"D\",9,1],[\"B\",9,1],[\"C\",9,1],[\"A\",9,1],[\"B\",2,1],[\"B\",9,0],[\"D\",10,1],[\"E\",9,1],[\"A\",-1,1],[\"F\",12,1],[\"G\",7,1],[\"C\",0,0]],\"expected\":[[\"A\",9],[\"C\",9],[\"D\",9]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v37","start_ns":1798633590537589053,"saves":[[1798633601442313299,"{\"rows\":[[\"A\",-1],[\"B\",4],[\"A\",1],[\"C\",0],[\"B\",-4],[\"A\",-1],[\"D\",2],[\"C\",-12],[\"E\",-3],[\"D\",2],[\"E\",4],[\"F\",-2]],\"expected\":[[\"reject\",0],[\"ok\",4],[\"reject\",4],[\"ok\",4],[\"duplicate\",4],[\"ok\",3],[\"reject\",3],[\"duplicate\",3],[\"ok\",0],[\"ok\",2],[\"duplicate\",2],[\"ok\",0]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v38","start_ns":1798633618497086390,"saves":[[1798633632664392967,"{\"rows\":[[\"A\",9,1],[\"G\",5,1],[\"F\",5,1],[\"E\",5,1],[\"D\",5,1],[\"C\",5,1],[\"B\",5,1],[\"A\",0,1],[\"E\",9,1],[\"G\",9,0],[\"E\",-1,1],[\"H\",10,1]],\"expected\":[[\"E\",9],[\"B\",5],[\"C\",5],[\"D\",5],[\"F\",5]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v39","start_ns":1798633627879676153,"saves":[[1798633635279166567,"{\"rows\":[[\"A\",4],[\"A\",3],[\"B\",1],[\"B\",-4],[\"A\",-3],[\"B\",-3],[\"C\",-12],[\"C\",12],[\"C\",0],[\"B\",3],[\"D\",3],[\"E\",0]],\"expected\":[[\"reject\",0],[\"ok\",3],[\"reject\",3],[\"reject\",3],[\"duplicate\",3],[\"ok\",0],[\"reject\",0],[\"reject\",0],[\"ok\",0],[\"duplicate\",0],[\"ok\",3],[\"ok\",3]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v40","start_ns":1798633648398011635,"saves":[[1798633658429491528,"{\"rows\":[[\"H\",9,1],[\"G\",9,1],[\"D\",7,1],[\"C\",4,1],[\"B\",7,1],[\"A\",7,1],[\"H\",7,1],[\"G\",10,1],[\"B\",-1,1],[\"D\",8,0],[\"C\",7,1],[\"E\",7,1]],\"expected\":[[\"G\",9],[\"A\",7],[\"B\",7],[\"C\",7]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v41","start_ns":1798633654401640569,"saves":[[1798633663699256392,"{\"rows\":[[\"A\",-1],[\"B\",0],[\"A\",5],[\"A\",1],[\"C\",1],[\"D\",-5],[\"C\",1],[\"B\",-12],[\"C\",0],[\"E\",4],[\"F\",-12],[\"F\",-5]],\"expected\":[[\"reject\",0],[\"ok\",0],[\"ok\",5],[\"duplicate\",5],[\"reject\",5],[\"ok\",0],[\"ok\",1],[\"duplicate\",1],[\"duplicate\",1],[\"ok\",5],[\"reject\",5],[\"ok\",0]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v42","start_ns":1798633671761068983,"saves":[[1798633678533981653,"{\"rows\":[[\"A\",-1],[\"B\",6],[\"A\",1],[\"C\",0],[\"B\",-12],[\"D\",-6],[\"A\",0],[\"C\",-1],[\"E\",12],[\"F\",3],[\"E\",-3],[\"D\",6]],\"expected\":[[\"reject\",0],[\"ok\",6],[\"reject\",6],[\"ok\",6],[\"duplicate\",6],[\"ok\",0],[\"ok\",0],[\"duplicate\",0],[\"reject\",0],[\"ok\",3],[\"ok\",0],[\"duplicate\",0]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v43","start_ns":1798633680226652744,"saves":[[1798633689394438555,"{\"rows\":[[\"B\",2,4],[\"C\",1,5],[\"C\",4,5],[\"B\",0,7],[\"B\",3,4],[\"D\",1,2],[\"E\",0,1],[\"F\",5,6],[\"G\",-1,0],[\"G\",0,6],[\"H\",6,6],[\"H\",5,4]],\"expected\":[\"ok\",\"overlap\",\"ok\",\"invalid\",\"duplicate\",\"ok\",\"ok\",\"ok\",\"invalid\",\"overlap\",\"invalid\",\"invalid\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v44","start_ns":1798633690645528880,"saves":[[1798633705609402206,"{\"rows\":[[\"A\",1,2],[\"B\",1,3],[\"C\",2,3],[\"A\",3,4],[\"B\",0,1],[\"B\",0,2],[\"A\",-1,1],[\"D\",1,2],[\"D\",3,4],[\"E\",0,4],[\"D\",4,4],[\"E\",0,5]],\"expected\":[\"ok\",\"overlap\",\"ok\",\"duplicate\",\"ok\",\"duplicate\",\"invalid\",\"overlap\",\"ok\",\"overlap\",\"invalid\",\"invalid\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v45","start_ns":1798633703307283299,"saves":[[1798633715057470354,"{\"rows\":[[\"A\",1,2],[\"B\",0,2],[\"B\",0,1],[\"C\",2,4],[\"C\",2,3],[\"D\",0,3],[\"A\",3,3],[\"A\",2,3],[\"D\",-1,0],[\"E\",-12,12],[\"D\",3,2],[\"D\",1,3]],\"expected\":[\"ok\",\"overlap\",\"ok\",\"invalid\",\"ok\",\"overlap\",\"invalid\",\"duplicate\",\"invalid\",\"invalid\",\"invalid\",\"overlap\"]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v46","start_ns":1798633721952676115,"saves":[[1798633739014304425,"{\"rows\":[[\"H\",9,1],[\"A\",9,1],[\"B\",10,1],[\"C\",-1,1],[\"D\",0,1],[\"E\",8,1],[\"F\",9,1],[\"G\",9,1],[\"H\",10,1],[\"A\",-1,1],[\"B\",9,0],[\"G\",0,1]],\"expected\":[[\"A\",9],[\"F\",9],[\"H\",9],[\"E\",8]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v47","start_ns":1798633731777029846,"saves":[[1798633741519895354,"{\"rows\":[[\"H\",9,1],[\"D\",7,1],[\"C\",7,1],[\"B\",2,1],[\"A\",9,1],[\"H\",1,1],[\"D\",10,1],[\"C\",-1,1],[\"B\",7,1],[\"A\",0,0],[\"E\",7,1],[\"F\",8,1]],\"expected\":[[\"A\",9],[\"F\",8],[\"B\",7],[\"C\",7]]}"]],"input_tokens":null,"output_tokens":null,"cost_usd":null}]
```

### rows

```text
[["ranking",6,[[["A",3,1],["B",3,1],["C",3,1],["D",3,1],["E",3,1],["F",3,1],["G",3,1]],[["A",1,1],["B",4,1]],[["B",3,1],["A",3,1]],[["A",1,1],["A",2,1]],[["A",0,1]],[["A",4,0]]],"{\"rows\":[[\"H\",9,1],[\"A\",9,1],[\"B\",8,1],[\"C\",7,1],[\"D\",6,1],[\"E\",5,1],[\"F\",5,1],[\"A\",5,1],[\"B\",10,1],[\"H\",0,0],[\"C\",-1,1],[\"G\",7,0]],\"expected\":[[\"H\",9],[\"B\",8],[\"C\",7],[\"D\",6],[\"A\",5],[\"E\",5]]}"],["booking",3,[[["A",0,1],["B",0,1]],[["A",0,1],["B",1,2],["C",0,1]],[["A",0,1],["A",1,2]],[["B",-1,0],["B",1,2]]],"{\"rows\":[[\"A\",-12,1],[\"A\",2,3],[\"B\",3,3],[\"B\",1,2],[\"C\",0,1],[\"D\",0,3],[\"D\",3,4],[\"A\",2,12],[\"A\",1,2],[\"E\",0,0],[\"D\",2,3],[\"F\",2,1]],\"expected\":[\"invalid\",\"ok\",\"invalid\",\"ok\",\"ok\",\"overlap\",\"invalid\",\"invalid\",\"duplicate\",\"invalid\",\"overlap\",\"invalid\"]}"],["ledger",6,[[["A",7]],[["A",6]],[["A",-1]],[["A",1],["B",-1]],[["A",1],["A",1]],[["A",0]],[["A",-1],["A",1]]],"{\"rows\":[[\"A\",0],[\"B\",6],[\"C\",1],[\"A\",-6],[\"C\",-6],[\"B\",12],[\"D\",-12],[\"D\",6],[\"E\",0],[\"F\",-7],[\"E\",-6],[\"F\",-6]],\"expected\":[[\"ok\",0],[\"ok\",6],[\"reject\",6],[\"duplicate\",6],[\"ok\",0],[\"duplicate\",0],[\"reject\",0],[\"ok\",6],[\"ok\",6],[\"reject\",6],[\"duplicate\",6],[\"ok\",0]]}"],["ledger",4,[[["A",5]],[["A",4]],[["A",1],["A",1]],[["A",0]]],"{\"rows\":[[\"A\",-12],[\"B\",4],[\"A\",1],[\"C\",0],[\"B\",-4],[\"D\",-5],[\"D\",-4],[\"C\",-1],[\"A\",4],[\"E\",12],[\"E\",-3],[\"F\",-1]],\"expected\":[[\"reject\",0],[\"ok\",4],[\"reject\",4],[\"ok\",4],[\"duplicate\",4],[\"reject\",4],[\"ok\",0],[\"duplicate\",0],[\"ok\",4],[\"reject\",4],[\"ok\",1],[\"ok\",0]]}"],["ledger",4,[[["A",5]],[["A",4]],[["A",1],["A",1]],[["A",0]]],"{\"rows\":[[\"A\",-1],[\"B\",4],[\"A\",1],[\"B\",-4],[\"C\",-4],[\"A\",0],[\"A\",4],[\"D\",-12],[\"E\",3],[\"D\",-3],[\"D\",12],[\"F\",4]],\"expected\":[[\"reject\",0],[\"ok\",4],[\"reject\",4],[\"duplicate\",4],[\"ok\",0],[\"ok\",0],[\"duplicate\",0],[\"reject\",0],[\"ok\",3],[\"ok\",0],[\"duplicate\",0],[\"ok\",4]]}"],["ranking",3,[[["A",1,1],["B",4,1]],[["B",3,1],["A",3,1]],[["A",1,1],["A",2,1]],[["A",0,1]],[["A",4,0]]],"{\"rows\":[[\"D\",9,1],[\"C\",9,1],[\"B\",8,1],[\"A\",9,1],[\"H\",0,1],[\"E\",-1,1],[\"F\",10,1],[\"A\",10,1],[\"B\",9,1],[\"C\",0,0],[\"D\",-1,1],[\"G\",9,0]],\"expected\":[[\"A\",9],[\"B\",9],[\"C\",9]]}"],["ledger",3,[[["A",-1]],[["A",1],["B",-1]],[["A",1],["A",1]],[["A",0]]],"{\"rows\":[[\"A\",4],[\"A\",3],[\"A\",-12],[\"B\",1],[\"C\",-3],[\"B\",1],[\"D\",-2],[\"E\",0],[\"E\",2],[\"D\",-1],[\"F\",12],[\"F\",0]],\"expected\":[[\"reject\",0],[\"ok\",3],[\"duplicate\",3],[\"reject\",3],[\"ok\",0],[\"ok\",1],[\"reject\",1],[\"ok\",1],[\"duplicate\",1],[\"ok\",0],[\"reject\",0],[\"ok\",0]]}"],["ledger",5,[[["A",6]],[["A",5]],[["A",-1]],[["A",1],["B",-1]]],"{\"rows\":[[\"A\",-12],[\"B\",0],[\"A\",5],[\"C\",1],[\"B\",-5],[\"D\",-6],[\"C\",-5],[\"D\",5],[\"E\",0],[\"F\",12],[\"E\",-5],[\"F\",-5]],\"expected\":[[\"reject\",0],[\"ok\",0],[\"ok\",5],[\"reject\",5],[\"duplicate\",5],[\"reject\",5],[\"ok\",0],[\"ok\",5],[\"ok\",5],[\"reject\",5],[\"duplicate\",5],[\"ok\",0]]}"],["ranking",5,[[["A",3,1],["B",3,1],["C",3,1],["D",3,1],["E",3,1],["F",3,1]],[["A",1,1],["B",4,1]],[["B",3,1],["A",3,1]]],"{\"rows\":[[\"A\",9,1],[\"C\",5,1],[\"B\",0,1],[\"D\",9,1],[\"E\",5,1],[\"F\",5,1],[\"G\",9,1],[\"A\",0,1],[\"C\",10,1],[\"B\",9,0],[\"H\",5,1],[\"H\",-1,1]],\"expected\":[[\"D\",9],[\"G\",9],[\"C\",5],[\"E\",5],[\"F\",5]]}"],["ranking",3,[[["A",1,1],["B",4,1]],[["B",3,1],["A",3,1]],[["A",1,1],["A",2,1]],[["A",0,1]],[["A",4,0]]],"{\"rows\":[[\"H\",9,1],[\"B\",9,1],[\"A\",9,1],[\"C\",9,1],[\"D\",9,1],[\"C\",0,1],[\"A\",10,1],[\"B\",-1,1],[\"D\",0,0],[\"E\",-12,1],[\"F\",12,1],[\"G\",0,1]],\"expected\":[[\"A\",9],[\"B\",9],[\"D\",9]]}"],["booking",5,[[["A",0,6]],[["A",0,5]],[["A",1,1]],[["A",0,1],["B",0,1]],[["A",0,1],["B",1,2],["C",0,1]]],"{\"rows\":[[\"A\",1,2],[\"A\",-1,2],[\"A\",1,2],[\"A\",2,3],[\"B\",0,5],[\"B\",2,4],[\"C\",0,1],[\"D\",3,5],[\"D\",4,5],[\"E\",-12,-1],[\"E\",5,4],[\"E\",0,5]],\"expected\":[\"ok\",\"invalid\",\"duplicate\",\"duplicate\",\"overlap\",\"ok\",\"ok\",\"overlap\",\"ok\",\"invalid\",\"invalid\",\"overlap\"]}"],["ranking",5,[[["A",3,1],["B",3,1],["C",3,1],["D",3,1],["E",3,1],["F",3,1]],[["A",1,1],["B",4,1]],[["B",3,1],["A",3,1]]],"{\"rows\":[[\"H\",9,1],[\"A\",9,1],[\"B\",7,1],[\"C\",7,1],[\"D\",7,1],[\"E\",7,1],[\"F\",7,1],[\"H\",0,1],[\"A\",-1,1],[\"C\",9,0],[\"G\",10,1],[\"H\",12,1]],\"expected\":[[\"A\",9],[\"B\",7],[\"C\",7],[\"D\",7],[\"E\",7]]}"],["ledger",5,[[["A",6]],[["A",5]],[["A",-1]],[["A",1],["B",-1]]],"{\"rows\":[[\"A\",6],[\"A\",0],[\"A\",5],[\"B\",-1],[\"C\",5],[\"B\",-1],[\"C\",10],[\"D\",2],[\"E\",-4],[\"D\",-1],[\"D\",5],[\"D\",-12]],\"expected\":[[\"reject\",0],[\"ok\",0],[\"duplicate\",0],[\"reject\",0],[\"ok\",5],[\"ok\",4],[\"duplicate\",4],[\"reject\",4],[\"ok\",0],[\"reject\",0],[\"ok\",5],[\"duplicate\",5]]}"],["booking",3,[[["A",0,1],["B",0,1]],[["A",0,1],["B",1,2],["C",0,1]],[["A",0,1],["A",1,2]],[["B",-1,0],["B",1,2]]],"{\"rows\":[[\"A\",1,2],[\"B\",0,2],[\"B\",0,1],[\"A\",0,4],[\"A\",0,1],[\"C\",2,2],[\"C\",2,3],[\"D\",0,3],[\"E\",3,4],[\"D\",-1,1],[\"D\",1,3],[\"C\",2,3]],\"expected\":[\"ok\",\"overlap\",\"ok\",\"invalid\",\"duplicate\",\"invalid\",\"ok\",\"overlap\",\"invalid\",\"invalid\",\"overlap\",\"duplicate\"]}"],["booking",6,[[["A",0,7]],[["A",0,6]],[["A",1,1]],[["A",0,1],["B",0,1]],[["A",0,1],["B",1,2],["C",0,1]],[["A",0,1],["A",1,2]],[["B",-1,0],["B",1,2]],[["B",-1,0],["B",1,2]]],"{\"rows\":[[\"A\",2,3],[\"B\",1,4],[\"B\",0,1],[\"A\",3,4],[\"A\",-1,2],[\"C\",3,5],[\"D\",1,4],[\"D\",1,2],[\"E\",5,6],[\"E\",6,6],[\"F\",0,6],[\"F\",6,5]],\"expected\":[\"ok\",\"overlap\",\"ok\",\"duplicate\",\"invalid\",\"ok\",\"overlap\",\"ok\",\"ok\",\"invalid\",\"overlap\",\"invalid\"]}"],["ranking",3,[[["A",1,1],["B",4,1]],[["B",3,1],["A",3,1]],[["A",1,1],["A",2,1]],[["A",0,1]],[["A",4,0]]],"{\"rows\":[[\"H\",9,1],[\"C\",9,1],[\"D\",9,1],[\"B\",9,1],[\"A\",9,1],[\"A\",0,1],[\"D\",10,1],[\"C\",-1,1],[\"B\",9,0],[\"E\",10,1],[\"F\",-1,1],[\"B\",0,0]],\"expected\":[[\"B\",9],[\"C\",9],[\"D\",9]]}"],["ranking",5,[[["A",3,1],["B",3,1],["C",3,1],["D",3,1],["E",3,1],["F",3,1]],[["A",1,1],["B",4,1]],[["B",3,1],["A",3,1]]],"{\"rows\":[[\"H\",9,1],[\"A\",9,1],[\"G\",8,1],[\"F\",0,1],[\"E\",1,1],[\"D\",0,1],[\"C\",0,1],[\"B\",-1,1],[\"G\",10,1],[\"A\",0,1],[\"C\",9,1],[\"H\",0,0]],\"expected\":[[\"C\",9],[\"H\",9],[\"G\",8],[\"E\",1],[\"A\",0]]}"],["booking",5,[[["A",0,6]],[["A",0,5]],[["A",1,1]],[["A",0,1],["B",0,1]],[["A",0,1],["B",1,2],["C",0,1]]],"{\"rows\":[[\"A\",-1,1],[\"A\",4,5],[\"B\",5,6],[\"B\",3,4],[\"C\",0,1],[\"D\",1,2],[\"E\",2,3],[\"F\",0,5],[\"A\",5,5],[\"A\",0,5],[\"G\",3,2],[\"F\",4,5]],\"expected\":[\"invalid\",\"ok\",\"invalid\",\"ok\",\"ok\",\"ok\",\"ok\",\"overlap\",\"invalid\",\"duplicate\",\"invalid\",\"overlap\"]}"],["booking",6,[[["A",0,7]],[["A",0,6]],[["A",1,1]],[["A",0,1],["B",0,1]],[["A",0,1],["B",1,2],["C",0,1]],[["A",0,1],["A",1,2]],[["B",-1,0],["B",1,2]],[["B",-1,0],["B",1,2]]],"{\"rows\":[[\"A\",1,2],[\"B\",3,4],[\"C\",1,4],[\"C\",2,3],[\"D\",0,1],[\"E\",4,5],[\"F\",5,6],[\"G\",0,6],[\"A\",-12,1],[\"B\",6,6],[\"C\",1,2],[\"H\",6,12]],\"expected\":[\"ok\",\"ok\",\"overlap\",\"ok\",\"ok\",\"ok\",\"ok\",\"overlap\",\"invalid\",\"invalid\",\"duplicate\",\"invalid\"]}"],["ledger",6,[[["A",7]],[["A",6]],[["A",-1]],[["A",1],["B",-1]],[["A",1],["A",1]],[["A",0]],[["A",-1],["A",1]]],"{\"rows\":[[\"A\",0],[\"B\",6],[\"A\",-12],[\"C\",1],[\"D\",-6],[\"B\",-12],[\"C\",-1],[\"E\",3],[\"C\",3],[\"F\",-7],[\"F\",-6],[\"C\",7]],\"expected\":[[\"ok\",0],[\"ok\",6],[\"duplicate\",6],[\"reject\",6],[\"ok\",0],[\"duplicate\",0],[\"reject\",0],[\"ok\",3],[\"ok\",6],[\"reject\",6],[\"ok\",0],[\"duplicate\",0]]}"],["ledger",3,[[["A",-1]],[["A",1],["B",-1]],[["A",1],["A",1]],[["A",0]]],"{\"rows\":[[\"A\",4],[\"B\",-12],[\"A\",3],[\"C\",1],[\"A\",-3],[\"D\",0],[\"B\",-4],[\"B\",-3],[\"C\",-1],[\"C\",3],[\"D\",12],[\"H\",-3]],\"expected\":[[\"reject\",0],[\"reject\",0],[\"ok\",3],[\"reject\",3],[\"duplicate\",3],[\"ok\",3],[\"reject\",3],[\"ok\",0],[\"reject\",0],[\"ok\",3],[\"duplicate\",3],[\"ok\",0]]}"],["booking",5,[[["A",0,6]],[["A",0,5]],[["A",1,1]],[["A",0,1],["B",0,1]],[["A",0,1],["B",1,2],["C",0,1]]],"{\"rows\":[[\"A\",-1,1],[\"A\",0,1],[\"B\",0,1],[\"B\",1,2],[\"A\",0,6],[\"A\",1,2],[\"A\",2,3],[\"C\",4,2],[\"C\",3,4],[\"D\",2,4],[\"D\",2,3],[\"E\",4,5]],\"expected\":[\"invalid\",\"ok\",\"overlap\",\"ok\",\"invalid\",\"duplicate\",\"duplicate\",\"invalid\",\"ok\",\"overlap\",\"ok\",\"ok\"]}"],["booking",4,[[["A",0,5]],[["A",0,4]],[["A",1,1]],[["A",0,1],["A",1,2]],[["B",-1,0],["B",1,2]]],"{\"rows\":[[\"A\",-12,-11],[\"A\",0,1],[\"B\",1,2],[\"C\",0,4],[\"C\",2,3],[\"D\",3,4],[\"E\",4,5],[\"E\",0,1],[\"D\",3,12],[\"D\",0,1],[\"F\",4,4],[\"G\",0,4]],\"expected\":[\"invalid\",\"ok\",\"ok\",\"overlap\",\"ok\",\"ok\",\"invalid\",\"overlap\",\"invalid\",\"duplicate\",\"invalid\",\"overlap\"]}"],["ledger",4,[[["A",5]],[["A",4]],[["A",1],["A",1]],[["A",0]]],"{\"rows\":[[\"A\",-1],[\"B\",3],[\"A\",2],[\"C\",1],[\"A\",0],[\"A\",-12],[\"D\",-5],[\"E\",-4],[\"D\",4],[\"B\",-4],[\"F\",-4],[\"D\",0]],\"expected\":[[\"reject\",0],[\"ok\",3],[\"reject\",3],[\"ok\",4],[\"ok\",4],[\"duplicate\",4],[\"reject\",4],[\"ok\",0],[\"ok\",4],[\"duplicate\",4],[\"ok\",0],[\"duplicate\",0]]}"],["ranking",6,[[["A",3,1],["B",3,1],["C",3,1],["D",3,1],["E",3,1],["F",3,1],["G",3,1]],[["A",1,1],["B",4,1]],[["B",3,1],["A",3,1]],[["A",1,1],["A",2,1]],[["A",0,1]],[["A",4,0]]],"{\"rows\":[[\"H\",9,1],[\"A\",0,1],[\"B\",9,1],[\"C\",8,1],[\"D\",0,1],[\"E\",5,1],[\"F\",5,1],[\"G\",0,1],[\"H\",-1,1],[\"B\",10,1],[\"E\",9,0],[\"C\",0,1]],\"expected\":[[\"B\",9],[\"H\",9],[\"E\",5],[\"F\",5],[\"A\",0],[\"C\",0]]}"],["ledger",3,[[["A",-1]],[["A",1],["B",-1]],[["A",1],["A",1]],[["A",0]]],"{\"rows\":[[\"A\",3],[\"B\",1],[\"C\",-4],[\"D\",0],[\"A\",-3],[\"B\",-3],[\"C\",-1],[\"E\",12],[\"F\",-12],[\"C\",3],[\"B\",1],[\"E\",-3]],\"expected\":[[\"ok\",3],[\"reject\",3],[\"reject\",3],[\"ok\",3],[\"duplicate\",3],[\"ok\",0],[\"reject\",0],[\"reject\",0],[\"reject\",0],[\"ok\",3],[\"duplicate\",3],[\"ok\",0]]}"],["ranking",6,[[["A",3,1],["B",3,1],["C",3,1],["D",3,1],["E",3,1],["F",3,1],["G",3,1]],[["A",1,1],["B",4,1]],[["B",3,1],["A",3,1]],[["A",1,1],["A",2,1]],[["A",0,1]],[["A",4,0]]],"{\"rows\":[[\"H\",9,1],[\"G\",8,1],[\"F\",9,1],[\"B\",9,1],[\"A\",9,1],[\"H\",10,1],[\"C\",9,1],[\"G\",-1,1],[\"D\",8,1],[\"F\",0,1],[\"E\",8,1],[\"B\",9,0]],\"expected\":[[\"A\",9],[\"B\",9],[\"C\",9],[\"H\",9],[\"D\",8],[\"E\",8]]}"],["booking",3,[[["A",0,1],["B",0,1]],[["A",0,1],["B",1,2],["C",0,1]],[["A",0,1],["A",1,2]],[["B",-1,0],["B",1,2]]],"{\"rows\":[[\"A\",-12,1],[\"A\",2,3],[\"A\",3,3],[\"B\",1,12],[\"B\",1,3],[\"B\",1,2],[\"C\",0,3],[\"C\",0,1],[\"D\",0,3],[\"D\",3,4],[\"C\",2,3],[\"E\",0,-12]],\"expected\":[\"invalid\",\"ok\",\"invalid\",\"invalid\",\"overlap\",\"ok\",\"overlap\",\"ok\",\"overlap\",\"invalid\",\"duplicate\",\"invalid\"]}"],["booking",6,[[["A",0,7]],[["A",0,6]],[["A",1,1]],[["A",0,1],["B",0,1]],[["A",0,1],["B",1,2],["C",0,1]],[["A",0,1],["A",1,2]],[["B",-1,0],["B",1,2]],[["B",-1,0],["B",1,2]]],"{\"rows\":[[\"C\",2,4],[\"B\",1,3],[\"B\",0,2],[\"C\",3,7],[\"C\",1,5],[\"D\",0,6],[\"E\",1,2],[\"D\",4,6],[\"H\",6,7],[\"F\",4,3],[\"F\",5,6],[\"D\",-1,12]],\"expected\":[\"ok\",\"overlap\",\"ok\",\"invalid\",\"duplicate\",\"overlap\",\"overlap\",\"ok\",\"invalid\",\"invalid\",\"overlap\",\"invalid\"]}"],["ledger",5,[[["A",6]],[["A",5]],[["A",-1]],[["A",1],["B",-1]]],"{\"rows\":[[\"A\",-1],[\"B\",0],[\"B\",12],[\"A\",5],[\"C\",1],[\"D\",-5],[\"A\",-12],[\"C\",5],[\"E\",0],[\"E\",-12],[\"F\",-6],[\"F\",-5]],\"expected\":[[\"reject\",0],[\"ok\",0],[\"duplicate\",0],[\"ok\",5],[\"reject\",5],[\"ok\",0],[\"duplicate\",0],[\"ok\",5],[\"ok\",5],[\"duplicate\",5],[\"reject\",5],[\"ok\",0]]}"],["ranking",4,[[["A",3,1],["B",3,1],["C",3,1],["D",3,1],["E",3,1]],[["A",1,1],["A",2,1]],[["A",0,1]],[["A",4,0]]],"{\"rows\":[[\"H\",9,1],[\"B\",9,1],[\"D\",6,1],[\"C\",5,1],[\"E\",0,1],[\"A\",8,1],[\"A\",2,1],[\"B\",10,1],[\"H\",-1,1],[\"C\",8,1],[\"G\",7,0],[\"D\",9,0]],\"expected\":[[\"B\",9],[\"H\",9],[\"C\",8],[\"D\",6]]}"],["ledger",6,[[["A",7]],[["A",6]],[["A",-1]],[["A",1],["B",-1]],[["A",1],["A",1]],[["A",0]],[["A",-1],["A",1]]],"{\"rows\":[[\"A\",6],[\"B\",1],[\"C\",0],[\"C\",-12],[\"D\",-7],[\"D\",-6],[\"B\",6],[\"E\",-12],[\"E\",-5],[\"F\",6],[\"F\",5],[\"A\",12]],\"expected\":[[\"ok\",6],[\"reject\",6],[\"ok\",6],[\"duplicate\",6],[\"reject\",6],[\"ok\",0],[\"ok\",6],[\"reject\",6],[\"ok\",1],[\"reject\",1],[\"ok\",6],[\"duplicate\",6]]}"],["booking",4,[[["A",0,5]],[["A",0,4]],[["A",1,1]],[["A",0,1],["A",1,2]],[["B",-1,0],["B",1,2]]],"{\"rows\":[[\"A\",1,2],[\"B\",2,3],[\"C\",0,2],[\"C\",0,1],[\"D\",3,4],[\"A\",0,4],[\"A\",4,4],[\"E\",0,4],[\"E\",3,2],[\"F\",-1,2],[\"G\",3,4],[\"B\",3,5]],\"expected\":[\"ok\",\"ok\",\"overlap\",\"ok\",\"ok\",\"duplicate\",\"invalid\",\"overlap\",\"invalid\",\"invalid\",\"overlap\",\"invalid\"]}"],["ranking",6,[[["A",3,1],["B",3,1],["C",3,1],["D",3,1],["E",3,1],["F",3,1],["G",3,1]],[["A",1,1],["B",4,1]],[["B",3,1],["A",3,1]],[["A",1,1],["A",2,1]],[["A",0,1]],[["A",4,0]]],"{\"rows\":[[\"H\",9,1],[\"B\",9,1],[\"A\",9,1],[\"D\",9,1],[\"G\",7,1],[\"C\",7,1],[\"F\",0,1],[\"E\",7,1],[\"B\",2,1],[\"A\",10,1],[\"D\",-1,1],[\"H\",0,0]],\"expected\":[[\"A\",9],[\"D\",9],[\"H\",9],[\"C\",7],[\"E\",7],[\"G\",7]]}"],["booking",5,[[["A",0,6]],[["A",0,5]],[["A",1,1]],[["A",0,1],["B",0,1]],[["A",0,1],["B",1,2],["C",0,1]]],"{\"rows\":[[\"A\",-1,1],[\"A\",0,2],[\"A\",2,6],[\"A\",2,3],[\"B\",2,3],[\"C\",1,4],[\"C\",3,4],[\"D\",1,2],[\"D\",0,0],[\"D\",4,5],[\"C\",0,1],[\"B\",5,5]],\"expected\":[\"invalid\",\"ok\",\"invalid\",\"duplicate\",\"ok\",\"overlap\",\"ok\",\"overlap\",\"invalid\",\"ok\",\"duplicate\",\"invalid\"]}"],["booking",4,[[["A",0,5]],[["A",0,4]],[["A",1,1]],[["A",0,1],["A",1,2]],[["B",-1,0],["B",1,2]]],"{\"rows\":[[\"A\",1,2],[\"B\",0,3],[\"C\",3,4],[\"B\",2,3],[\"A\",0,1],[\"A\",2,4],[\"A\",2,5],[\"D\",0,1],[\"E\",0,4],[\"E\",-1,0],[\"E\",4,4],[\"B\",1,2]],\"expected\":[\"ok\",\"overlap\",\"ok\",\"ok\",\"duplicate\",\"duplicate\",\"invalid\",\"ok\",\"overlap\",\"invalid\",\"invalid\",\"duplicate\"]}"],["ranking",3,[[["A",1,1],["B",4,1]],[["B",3,1],["A",3,1]],[["A",1,1],["A",2,1]],[["A",0,1]],[["A",4,0]]],"{\"rows\":[[\"D\",9,1],[\"B\",9,1],[\"C\",9,1],[\"A\",9,1],[\"B\",2,1],[\"B\",9,0],[\"D\",10,1],[\"E\",9,1],[\"A\",-1,1],[\"F\",12,1],[\"G\",7,1],[\"C\",0,0]],\"expected\":[[\"A\",9],[\"C\",9],[\"D\",9]]}"],["ledger",4,[[["A",5]],[["A",4]],[["A",1],["A",1]],[["A",0]]],"{\"rows\":[[\"A\",-1],[\"B\",4],[\"A\",1],[\"C\",0],[\"B\",-4],[\"A\",-1],[\"D\",2],[\"C\",-12],[\"E\",-3],[\"D\",2],[\"E\",4],[\"F\",-2]],\"expected\":[[\"reject\",0],[\"ok\",4],[\"reject\",4],[\"ok\",4],[\"duplicate\",4],[\"ok\",3],[\"reject\",3],[\"duplicate\",3],[\"ok\",0],[\"ok\",2],[\"duplicate\",2],[\"ok\",0]]}"],["ranking",5,[[["A",3,1],["B",3,1],["C",3,1],["D",3,1],["E",3,1],["F",3,1]],[["A",1,1],["B",4,1]],[["B",3,1],["A",3,1]]],"{\"rows\":[[\"A\",9,1],[\"G\",5,1],[\"F\",5,1],[\"E\",5,1],[\"D\",5,1],[\"C\",5,1],[\"B\",5,1],[\"A\",0,1],[\"E\",9,1],[\"G\",9,0],[\"E\",-1,1],[\"H\",10,1]],\"expected\":[[\"E\",9],[\"B\",5],[\"C\",5],[\"D\",5],[\"F\",5]]}"],["ledger",3,[[["A",-1]],[["A",1],["B",-1]],[["A",1],["A",1]],[["A",0]]],"{\"rows\":[[\"A\",4],[\"A\",3],[\"B\",1],[\"B\",-4],[\"A\",-3],[\"B\",-3],[\"C\",-12],[\"C\",12],[\"C\",0],[\"B\",3],[\"D\",3],[\"E\",0]],\"expected\":[[\"reject\",0],[\"ok\",3],[\"reject\",3],[\"reject\",3],[\"duplicate\",3],[\"ok\",0],[\"reject\",0],[\"reject\",0],[\"ok\",0],[\"duplicate\",0],[\"ok\",3],[\"ok\",3]]}"],["ranking",4,[[["A",3,1],["B",3,1],["C",3,1],["D",3,1],["E",3,1]],[["A",1,1],["A",2,1]],[["A",0,1]],[["A",4,0]]],"{\"rows\":[[\"H\",9,1],[\"G\",9,1],[\"D\",7,1],[\"C\",4,1],[\"B\",7,1],[\"A\",7,1],[\"H\",7,1],[\"G\",10,1],[\"B\",-1,1],[\"D\",8,0],[\"C\",7,1],[\"E\",7,1]],\"expected\":[[\"G\",9],[\"A\",7],[\"B\",7],[\"C\",7]]}"],["ledger",5,[[["A",6]],[["A",5]],[["A",-1]],[["A",1],["B",-1]]],"{\"rows\":[[\"A\",-1],[\"B\",0],[\"A\",5],[\"A\",1],[\"C\",1],[\"D\",-5],[\"C\",1],[\"B\",-12],[\"C\",0],[\"E\",4],[\"F\",-12],[\"F\",-5]],\"expected\":[[\"reject\",0],[\"ok\",0],[\"ok\",5],[\"duplicate\",5],[\"reject\",5],[\"ok\",0],[\"ok\",1],[\"duplicate\",1],[\"duplicate\",1],[\"ok\",5],[\"reject\",5],[\"ok\",0]]}"],["ledger",6,[[["A",7]],[["A",6]],[["A",-1]],[["A",1],["B",-1]],[["A",1],["A",1]],[["A",0]],[["A",-1],["A",1]]],"{\"rows\":[[\"A\",-1],[\"B\",6],[\"A\",1],[\"C\",0],[\"B\",-12],[\"D\",-6],[\"A\",0],[\"C\",-1],[\"E\",12],[\"F\",3],[\"E\",-3],[\"D\",6]],\"expected\":[[\"reject\",0],[\"ok\",6],[\"reject\",6],[\"ok\",6],[\"duplicate\",6],[\"ok\",0],[\"ok\",0],[\"duplicate\",0],[\"reject\",0],[\"ok\",3],[\"ok\",0],[\"duplicate\",0]]}"],["booking",6,[[["A",0,7]],[["A",0,6]],[["A",1,1]],[["A",0,1],["B",0,1]],[["A",0,1],["B",1,2],["C",0,1]],[["A",0,1],["A",1,2]],[["B",-1,0],["B",1,2]],[["B",-1,0],["B",1,2]]],"{\"rows\":[[\"B\",2,4],[\"C\",1,5],[\"C\",4,5],[\"B\",0,7],[\"B\",3,4],[\"D\",1,2],[\"E\",0,1],[\"F\",5,6],[\"G\",-1,0],[\"G\",0,6],[\"H\",6,6],[\"H\",5,4]],\"expected\":[\"ok\",\"overlap\",\"ok\",\"invalid\",\"duplicate\",\"ok\",\"ok\",\"ok\",\"invalid\",\"overlap\",\"invalid\",\"invalid\"]}"],["booking",4,[[["A",0,5]],[["A",0,4]],[["A",1,1]],[["A",0,1],["A",1,2]],[["B",-1,0],["B",1,2]]],"{\"rows\":[[\"A\",1,2],[\"B\",1,3],[\"C\",2,3],[\"A\",3,4],[\"B\",0,1],[\"B\",0,2],[\"A\",-1,1],[\"D\",1,2],[\"D\",3,4],[\"E\",0,4],[\"D\",4,4],[\"E\",0,5]],\"expected\":[\"ok\",\"overlap\",\"ok\",\"duplicate\",\"ok\",\"duplicate\",\"invalid\",\"overlap\",\"ok\",\"overlap\",\"invalid\",\"invalid\"]}"],["booking",3,[[["A",0,1],["B",0,1]],[["A",0,1],["B",1,2],["C",0,1]],[["A",0,1],["A",1,2]],[["B",-1,0],["B",1,2]]],"{\"rows\":[[\"A\",1,2],[\"B\",0,2],[\"B\",0,1],[\"C\",2,4],[\"C\",2,3],[\"D\",0,3],[\"A\",3,3],[\"A\",2,3],[\"D\",-1,0],[\"E\",-12,12],[\"D\",3,2],[\"D\",1,3]],\"expected\":[\"ok\",\"overlap\",\"ok\",\"invalid\",\"ok\",\"overlap\",\"invalid\",\"duplicate\",\"invalid\",\"invalid\",\"invalid\",\"overlap\"]}"],["ranking",4,[[["A",3,1],["B",3,1],["C",3,1],["D",3,1],["E",3,1]],[["A",1,1],["A",2,1]],[["A",0,1]],[["A",4,0]]],"{\"rows\":[[\"H\",9,1],[\"A\",9,1],[\"B\",10,1],[\"C\",-1,1],[\"D\",0,1],[\"E\",8,1],[\"F\",9,1],[\"G\",9,1],[\"H\",10,1],[\"A\",-1,1],[\"B\",9,0],[\"G\",0,1]],\"expected\":[[\"A\",9],[\"F\",9],[\"H\",9],[\"E\",8]]}"],["ranking",4,[[["A",3,1],["B",3,1],["C",3,1],["D",3,1],["E",3,1]],[["A",1,1],["A",2,1]],[["A",0,1]],[["A",4,0]]],"{\"rows\":[[\"H\",9,1],[\"D\",7,1],[\"C\",7,1],[\"B\",2,1],[\"A\",9,1],[\"H\",1,1],[\"D\",10,1],[\"C\",-1,1],[\"B\",7,1],[\"A\",0,0],[\"E\",7,1],[\"F\",8,1]],\"expected\":[[\"A\",9],[\"F\",8],[\"B\",7],[\"C\",7]]}"]]
```

### scores

```text
[[[4,5,7,8,9],[6],"valid"],[[4,5,6,8],[7,9],"valid"],[[4,5,6,7,8,9],[],"valid"],[[4,6,7,8],[5,9],"valid"],[[4,6,7,8],[5,9],"valid"],[[5,7,8,9],[4,6],"valid"],[[4,6,8,9],[5,7],"valid"],[[4,7,9],[5,6,8],"valid"],[[4,5],[6,7,8,9],"valid"],[[5,7,8,9],[4,6],"valid"],[[4,6,7,9],[5,8],"valid"],[[4,5],[6,7,8,9],"valid"],[[4,7,9],[5,6,8],"valid"],[[4,5,6,8],[7,9],"valid"],[[4,5,6,7,8,9],[],"valid"],[[5,7,8,9],[4,6],"valid"],[[4,5],[6,7,8,9],"valid"],[[4,6,7,9],[5,8],"valid"],[[4,5,6,7,8,9],[],"valid"],[[4,5,6,7,8,9],[],"valid"],[[4,6,8,9],[5,7],"valid"],[[4,6,7,9],[5,8],"valid"],[[5,7,8,9],[4,6],"valid"],[[4,6,7,8],[5,9],"valid"],[[4,5,7,8,9],[6],"valid"],[[4,6,8,9],[5,7],"valid"],[[4,5,7,8,9],[6],"valid"],[[4,5,6,8],[7,9],"valid"],[[4,5,6,7,8,9],[],"valid"],[[4,7,9],[5,6,8],"valid"],[[4,7,8,9],[5,6],"valid"],[[4,5,6,7,8,9],[],"valid"],[[5,7,8,9],[4,6],"valid"],[[4,5,7,8,9],[6],"valid"],[[4,6,7,9],[5,8],"valid"],[[5,7,8,9],[4],"valid"],[[5,7,8,9],[4,6],"valid"],[[4,6,7,8],[5,9],"valid"],[[4,5],[6,7,8,9],"valid"],[[4,6,8,9],[5,7],"valid"],[[4,7,8,9],[5,6],"valid"],[[4,7,9],[5,6,8],"valid"],[[4,5,6,7,8,9],[],"valid"],[[4,5,6,7,8,9],[],"valid"],[[5,7,8,9],[4,6],"valid"],[[4,5,6,8],[7,9],"valid"],[[4,7,8,9],[5,6],"valid"],[[4,7,8,9],[5,6],"valid"]]
```
