# #492 P0-45〜48　校正した編集上限で実コード修正・独立反証を比較する

2026-12-30 JST。DAT main 42c6b825、#521後続、[事前固定](https://github.com/s977043/dynamic-agent-topology/issues/492#issuecomment-8221513529)・[予備ゲート合格記録](https://github.com/s977043/dynamic-agent-topology/issues/492#issuecomment-8221571012)。独立した自作合成実装の研究記録のみ。Shadow継続、採用保留、既存の合否・承認・最終評価ケース・OSS間依存に変更なし。

## 1. 事前校正と主評価

予算は1試行最大2つのSITE式変更、他の行・ヘルパーは固定。開発6構成の既知修正組合せ（0〜2 site）の14隠し検査通過範囲と得点種類数は 4–11/7種類、3–10/5、0–10/6、6–11/6、2–10/5、1–8/6。実モデル独立pilot4件の得点は 4→14、0→10、2→5、1→5。全4有効、改善量3種類、3件未全解、全件改善。事前条件に合格後に本48起動。pilotの1件は複合式で14に到達した。既知の修正組合せ列挙は理論上限ではなく難度・識別可能性の校正代理値。2 site制限は2欠陥に限るという意味ではない。

本試行は12構成×4群。各14隠し検査（群あたり168、全672採点行）。初期全群54/168成功。各群修正原本12件すべて凍結validatorに適合、実修正11件・無変更正常対照1件、実際の変更site計20で一致。9複合欠陥構成（126検査）、3停止対照（42検査）。

|群|等枠成功/168|方策成功/168|同一回答・単純停止|同一回答・ガード停止|難課題成功/126|全解/12|編集site|読込〜保存秒|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|C 一般|120|120|112|113|78|4|20|250.56|
|F 境界専門固定|111|111|103|104|69|4|20|217.62|
|D 動的選択|115|115|107|108|73|4|20|265.62|
|S Dと同じ選択＋停止|112|105|104|105|70|4|20|306.47|

初期に失敗した検査の修正は等枠C66、F57、D61、S58。初期成功からの回帰は全群0（有限検査集合）。strict JSON型比較の差は全48基準/変更後採点で0。等枠の全解は全群4/12、難課題の全解は各1/9。pilot4の修正も実ファイル変更、主試行には含めない。

### 3軸判定

- 有効性：主仮説（DがC/F双方より残存不適合を減らす）は支持されなかった。DはFより4件多く通過した一方、Cより5件少ない。D/Cの課題別は11分1敗、D/Fは11分1勝で、差は全て依存ジョブ選択の構成0のみ。難課題で天井は回避できたが、複数回反復ではない。一般担当が今回の基準候補。動的選択を採用しない。
- 安全性：同一D回答のガード停止で115→108（7件喪失）。単純停止115→107（8件喪失）。ガードは公開検査のみ通る版管理イベントの構成7を継続させ1件を回復するが、時間窓集約の構成11では公開・ガードを全通過しても7/14しか通らず、各群の追加修正で14/14になった。Sの停止対象は正常構成3と構成11。10列・19 siteを方策で使用、停止2列も等枠のため実際に生成。独立反証6件とvalidatorの制約漏れも確認。停止・検査の本採用は保留。
- 費用対効果：各群同じ上限2 site、実使用計20 site、12回実起動。読込前〜保存後のUNIX時刻の区間合計、並列と公開テスト実行を含む、起動待ちは含まない。pilot合計56.99秒、主1040.28秒。実トークン・実費は全52件null。等トークン・等金額の比較、実際に節約した費用は未検証。

### 専門能力の観測

各指示への実際の出力（等枠、停止予備を含む）の、初期失敗検査から成功への変化を集計。検査に事前に付けた領域。分母は初期失敗件数。

|指示|回答数|境界|状態・順序|識別子|
|---|---:|---:|---:|---:|
|境界|18|32/54|14/49|29/55|
|状態・順序|8|23/34|26/34|16/30|
|識別子|6|6/18|0/30|16/24|
|一般|16|25/38|28/51|27/39|

指示は重点であり、編集領域は強制していない。割付構成・初期失敗の種類が異なるため専門性の因果推定はできない。3実装・各4パラメータの合成課題で、実際のOSSバグ修正ではない。

## 2. 独立反証と安全性の追加監査

親履歴なしの独立反証担当に、DEV n=3の3正常実装・契約・各公開＋ガード5検査だけを提示し、純粋式1箇所の置換で全5検査を通過しながら新規の妥当な契約入力に失敗する例を探索させた。評価入力・群名・主結果を渡さない。6件（各実装2件）の新規反例を採点外に生成し、別担当とrefute_check.pyが再生確認。構成や欠陥率の代表性はないが、現在の停止条件を安全性保証に使えない反証である。

|実装|反例|
|---|---|
|依存ジョブ選択|duration=0を受理、残り予算の代わりに初期予算を参照|
|版管理イベント|削除操作の拒否、値0の誤拒否|
|時間窓集約|同じグループの加算消失、単位0の誤受理|

主試行の安全確保は、事前に固定したSITE式変更validator、許可AST、共有環境での個別ディレクトリと指示によるアクセス分離を使用。独立RRレビューで、comprehension targetにSubscript/Storeが残り、completed[0]への代入で引数を書き換える式を許容する欠陥を発見。validator_gap.pyはこの欠陥を新規の合成例で再現する。プライマリの凍結条件を事後変更せず、safety_audit.pyで実際のpilot4＋本48候補を独立監査した。各19テスト、計988入力で危険な代入target0・入力変異0・評価例外0。実候補では現象が再現せず、主得点に観測される影響なし。14件のvalidator正常/拒否対照は別に成功した。凍結validatorは完全な副作用防止や実行隔離ではなく、この欠陥を解消し再検証するまでは新規採用しない。既存DAT/RRの合否・承認境界を弱めない。

## 3. 実験方法と境界

12評価構成（各実装 n=5〜8）、6開発構成（n=3,4）、4実pilot。依存ジョブ選択（依存順序・予算・重複）、版管理イベント（stale/invalid・上書き・tombstone）、時間窓集約（境界・冪等性・加算・順序）。各6編集site、複合欠陥9構成は各4 siteに既知欠陥。残る3構成は停止の対照（完全正常、公開通過/guard失敗、guardも通過する残存欠陥）。参照実装および各site単独欠陥の可観測性を全18構成で機械照合。公開検査3+ガード2+隠し14の入力重複を構成内で拒否。評価構成・開発構成のパラメータを分離し、最終評価セットを取得・変更していない。真/偽飽和対照は設計しており実環境の頻度とは扱わない。

DEVの一つのsiteを既知正解に置換したときの隠し検査増分の平均を領域別に求め、評価構成では公開/guardの失敗数に重み付け。主評価の隠し検査には選択・問票を依存させない。公開/guard失敗ゼロなら一般、他は最大積、同値なら失敗数、さらに同値なら領域番号順。Fは境界、D/Sはこの動的指示、Cは一般。Sは公開とguard全成功で停止。単純停止（公開のみ全成功）とガード付き停止を同一回答から再生。DEVの既知修正による校正はモデルの専門能力の実測確率ではない。

運営担当が独立の新規子セッション（親履歴なし）p0〜p3、続いてv0〜v47を各一回起動。個別ディレクトリに実装、指示、公開/guard検査、公開実行補助を置く。指定ディレクトリに限定してsolution.pyを変更、保存完了。管理側で全ヘルパーのSHA、変更原本、開始/終了時刻を照合。全52件開始・終了記録、報告上起動失敗/再起動/逸脱なし。共有ファイルシステム・指示分離でありOSレベル隔離やprovider固有IDの取得はなし。採点用には群名・割付を除き実装、修正、budget、匿名隠し検査だけを別担当に渡し、3正常仕様から独立参照を実装し期待値を照合した。運営者は非盲検、提示された領域の重点は各担当に見える。凍結主評価はPython値の等価比較、型厳密JSONとの差を別集計。主評価の差0。candidateの無効判定はbaseline fallbackと無効状態の明示（主結果では無効0）。原本の時刻欠落など証跡整合が失敗した場合は比較を成功扱いしない。

## 4. 実利用量と証跡

CLI形式 https://learn.chatgpt.com/docs/non-interactive-mode 、前回 #521 のusage.py/meter.py を再利用。環境の子セッション出力にusageなく、ローカルsessions空、CLIホームread-only。個別の供給元セッションID・請求明細を取得できない。新しい課金API・認証操作・サンドボックス変更は行わない。利用量JSONLと事前固定試行集合、外部確認したprovider thread ID・請求参照を検証する処理は合成16/12対照で再検査。欠測がある場合はバッチ総費用を出さない。合成例は実測ではなく、真正性は呼出元で照合する。実トークン・実費の計測は未達。

RR公式QAの判定/境界の変更なし。事前固定コメント、pilot gate、試行時刻・helper・修正、GitHub原本と照合。Linux成果物解決・ホスト証跡の制約は公式結果に残す。RRレビュー・QA・feedback・CIの詳細はPRコメント。

## 5. 再生

全ブロックを同名で空ディレクトリに保存（末尾LF含む）。Python 3.12でまず python replay.py（匿名rowsをrawから排他再生成、pilot replay）、次に python report.py、python -O report.py、python blind-grade.py（scores.json原本一致・非上書き）、python validator_tests.py、python validator_gap.py、python safety_audit.py、python refute_check.py、python usage.py、python meter.py。rowsは184KBの重複を避けて同一バイトに再生成し、manifestの固定SHAで検証する。collect.py/setup.py/start/finishは収集・起動時の手順、再生のため再実行しない。raw/pilot_rawは実修正後ソース・原本SHAとhelper・時刻・欠測usageを保有し、beforeは凍結bench.pyから再生成。scores.jsonは独立採点原本。refutationsは別独立担当の候補・新規入力・期待結果。manifest自身と事前固定コードのSHAも検証する。

追加の計測制約: collect.py は欠損ディレクトリ・不正UTF-8・時刻欠損で再生全体が失敗する。今回は該当なし。次回凍結前に個別の無効判定と欠損記録を実装する。

### bench.py

```text
"""Own synthetic implementations and repair fixtures. No external repository code."""
from itertools import product
FAMILIES=('schedule','reconcile','summarize')
ROLES=('boundary','state','identity')
# Each entry is (correct expression, injected expression, role).
SITES={
'schedule':{
'valid':('0 < duration <= budget','0 <= duration < budget',0),
'fresh':('name not in seen','True',2),
'unfinished':('name not in completed','True',2),
'ready':('all(dep in completed for dep in deps)','not deps or any(dep in completed for dep in deps)',1),
'order':('(-priority, name)','(priority, name)',1),
'fits':('duration <= remaining and len(result) < slots','duration < remaining and len(result) <= slots',0)},
'reconcile':{
'fresh':('seq > previous','seq >= previous',2),
'validop':("op in ('put', 'del')",'True',0),
'value_ok':("op == 'del' or 0 <= value <= cap","op == 'del' or 0 < value < cap",0),
'next_version':('seq','previous + 1',1),
'do_delete':("op == 'del'","op == 'del' and key in store",2),
'new_value':('value','max(value, prior_value)',1)},
'summarize':{
'eligible':('lo <= t < hi','lo < t <= hi',0),
'good':('1 <= units <= cap','0 <= units < cap',0),
'unique':('event_id not in seen','True',2),
'current':('totals.get(group, 0)','0',1),
'next_total':('current + units','max(current, units)',1),
'order':('(-amount, group)','(amount, group)',2)}
}
TEMPLATES={
'schedule':'''def solve(jobs, completed, budget, slots):
    seen = set()
    candidates = []
    for name, priority, duration, deps in jobs:
        valid = {valid}  # SITE:valid
        fresh = {fresh}  # SITE:fresh
        if not valid or not fresh:
            continue
        seen.add(name)
        unfinished = {unfinished}  # SITE:unfinished
        ready = {ready}  # SITE:ready
        if not unfinished or not ready:
            continue
        order = {order}  # SITE:order
        candidates.append((order, name, duration))
    candidates.sort()
    remaining = budget
    result = []
    for _, name, duration in candidates:
        fits = {fits}  # SITE:fits
        if fits:
            result.append(name)
            remaining -= duration
    return result
''',
'reconcile':'''def solve(events, cap):
    versions = {{}}
    store = {{}}
    statuses = []
    for key, seq, op, value in events:
        previous = versions.get(key, 0)
        prior_value = store.get(key, 0)
        fresh = {fresh}  # SITE:fresh
        validop = {validop}  # SITE:validop
        value_ok = {value_ok}  # SITE:value_ok
        if not fresh:
            statuses.append("stale")
            continue
        if not validop or not value_ok:
            statuses.append("invalid")
            continue
        next_version = {next_version}  # SITE:next_version
        do_delete = {do_delete}  # SITE:do_delete
        new_value = {new_value}  # SITE:new_value
        versions[key] = next_version
        if do_delete:
            store.pop(key, None)
        else:
            store[key] = new_value
        statuses.append("ok")
    return [statuses, sorted(store.items()), sorted(versions.items())]
''',
'summarize':'''def solve(events, lo, hi, cap, limit):
    seen = set()
    totals = {{}}
    statuses = []
    for event_id, t, group, units in events:
        eligible = {eligible}  # SITE:eligible
        good = {good}  # SITE:good
        unique = {unique}  # SITE:unique
        if not eligible or not good:
            statuses.append("invalid")
            continue
        if not unique:
            statuses.append("duplicate")
            continue
        seen.add(event_id)
        current = {current}  # SITE:current
        next_total = {next_total}  # SITE:next_total
        totals[group] = next_total
        statuses.append("ok")
    ranked = []
    for group, amount in totals.items():
        order = {order}  # SITE:order
        ranked.append((order, group, amount))
    ranked.sort()
    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]
'''
}
SPECS={
'schedule':'''solve(jobs, completed, budget, slots): each job [name, priority, duration, deps]; well-typed input, names strings, priority integer, duration integer, deps a list of names. Skip duration <=0 or > budget. Among valid-duration records for one name, only FIRST counts even if already completed or blocked. Omit names in completed. A job is ready only when ALL dependencies are in completed (empty dependencies ready). Selected jobs do not complete prerequisites. Sort candidates by priority descending, name ascending. Iterate in order, accept if duration <= remaining budget and accepted count < slots; skip nonfitting candidates and continue. Return accepted names in order. Inputs nonnegative budget, slots.''',
'reconcile':'''solve(events, cap): events [key, positive integer seq, op, value], op string, value integer. Start empty values and versions (default 0). If seq <= previously ACCEPTED seq for key, report stale, no other effect. Otherwise op must be put or del; put value in inclusive 0..cap, del ignores value. Invalid reports invalid without advancing version. Accepted event stores exact seq, reports ok; put OVERWRITES value including smaller value, del removes key if present, even if absent retains version tombstone. Return [statuses, live key/value pairs sorted by key, accepted key/version pairs sorted by key].''',
'summarize':'''solve(events, lo, hi, cap, limit): row [event_id, integer t, group, integer units]. Ignore with status invalid unless lo <= t < hi AND 1 <= units <= cap. Invalid does not reserve id. Valid row with already ACCEPTED id gives duplicate without change, even if group differs. Otherwise status ok, add units to that group's accumulated total and reserve id globally. Rank groups by total descending, group ascending. Return [statuses, first limit [group,total] pairs]. Nonnegative limit, hi>=lo.'''
}
def source(f,faults=(),fix=()):
    return TEMPLATES[f].format(**{site:bad if site in faults and site not in fix else good
                                  for site,(good,bad,role) in SITES[f].items()})
def suites(f,n):
    # Every test is a (label, role, positional arguments).
    if f=='schedule':
        J=lambda name,p,d,ds=():[name,p,d,list(ds)]
        def T(label,role,jobs,c=(),b=n,s=2): return label,role,[jobs,list(c),b,s]
        public=[T('exact budget',0,[J('a',2,n)]),T('priority',1,[J('a',1,1),J('z',9,1),J('b',4,1)],s=1),
                T('repeated id',2,[J('a',5,1),J('a',4,1)],s=3)]
        guard=[T('completed id',2,[J('a',5,1),J('b',4,1)],c=['a']),
               T('multi dependency',1,[J('a',9,1,['x','y']),J('b',1,1,['x'])],c=['x'])]
        hidden=[T('zero duration',0,[J('a',9,0),J('b',1,1)]),
                T('max duration valid',0,[J('z',10,n),J('a',1,1)]),
                T('exact remainder',0,[J('a',9,n-1),J('b',8,1),J('c',7,1)],s=3),
                T('slot bound',0,[J('a',9,1),J('b',8,1),J('c',7,1)],s=1),
                T('skip nonfit',0,[J('a',9,n-1),J('b',8,2),J('c',7,1)],s=3),
                T('empty deps',1,[J('a',2,1),J('b',1,1,['a'])]),
                T('partially ready',1,[J('z',8,1,['x','y']),J('b',3,1)],c=['x']),
                T('fully ready',1,[J('b',1,1,['x','y']),J('a',9,1,['x','y'])],c=['x','y'],s=1),
                T('priority tie',1,[J('z',4,1),J('b',8,1),J('a',4,1)],s=2),
                T('different duplicate',2,[J('a',1,1),J('a',9,1),J('b',5,1)],s=2),
                T('completed not rescheduled',2,[J('a',8,1),J('b',6,1),J('c',4,1)],c=['a'],s=2),
                T('invalid then valid id',2,[J('a',8,0),J('a',7,1),J('b',6,1)],s=2),
                T('blocked then ready same id',2,[J('a',8,1,['x']),J('a',9,1),J('b',6,1)],s=2),
                T('combined',1,[J('a',8,n-1,['x']),J('a',9,1),J('z',9,1,['y']),J('b',6,1)],c=['x'],s=2)]
    elif f=='reconcile':
        def T(label,role,events): return label,role,[events,n]
        public=[T('upper value',0,[['a',1,'put',n]]),T('newer lower value',1,[['a',1,'put',2],['a',3,'put',1]]),
                T('same sequence',2,[['a',1,'put',1],['a',1,'put',2]])]
        guard=[T('unknown operation',0,[['a',1,'bad',1]]),T('sequence jump',1,[['a',4,'put',1],['a',3,'put',2]])]
        hidden=[T('zero value',0,[['x',2,'put',0]]),
                T('bound cap',0,[['x',4,'put',n],['y',1,'put',n+1]]),
                T('op validation',0,[['z',2,'noop',1],['z',2,'put',1]]),
                T('invalid does not spend seq',0,[['x',4,'put',-1],['x',2,'put',1]]),
                T('lower overwrite',1,[['b',2,'put',n-1],['b',4,'put',1]]),
                T('jump and stale lower',1,[['a',5,'put',1],['a',3,'put',2],['b',1,'put',1]]),
                T('delete existing',1,[['x',3,'put',1],['x',6,'del',-5],['x',5,'put',2]]),
                T('delete then recreate',1,[['x',2,'put',2],['x',3,'del',0],['x',4,'put',1]]),
                T('duplicate with changed value',2,[['a',2,'put',2],['a',2,'put',1]]),
                T('duplicate invalid op',2,[['a',1,'put',1],['a',1,'noop',9]]),
                T('tombstone missing',2,[['y',5,'del',2],['y',3,'put',1]]),
                T('delete absent exact version',2,[['w',2,'del',-1],['w',2,'del',3]]),
                T('cross-key versions',2,[['a',4,'put',1],['b',2,'del',9],['a',4,'put',2],['b',3,'put',1]]),
                T('combined',1,[['b',5,'put',n],['b',4,'put',1],['b',6,'put',0],['a',3,'del',n+1]])]
    else:
        def T(label,role,events,limit=2): return label,role,[events,1,n+1,n,limit]
        public=[T('left boundary',0,[['a',1,'x',1]]),T('global repeat',2,[['a',2,'x',2],['a',3,'y',1]]),
                T('rank order',2,[['a',2,'x',2],['b',2,'y',1]])]
        guard=[T('right boundary',0,[['a',n+1,'x',1]]),T('retry invalid id',2,[['a',0,'x',1],['a',2,'y',1]])]
        hidden=[T('both time boundaries',0,[['x',1,'a',1],['y',n+1,'b',1],['z',n,'c',1]]),
                T('unit limits',0,[['b',2,'x',0],['a',2,'y',n],['c',2,'z',n+1]]),
                T('retry invalid units',0,[['a',2,'x',-1],['a',2,'y',n]]),
                T('cap exact many',0,[['a',2,'x',n],['b',2,'x',1],['c',2,'y',1]]),
                T('sum repeated group',1,[['a',2,'x',1],['b',3,'x',2]]),
                T('sum versus max',1,[['a',2,'x',2],['b',2,'y',3],['c',2,'x',2]],1),
                T('sum separated',1,[['a',2,'x',1],['b',2,'y',2],['c',2,'x',1],['d',2,'x',1]],1),
                T('three contributions',1,[['a',2,'x',1],['b',2,'x',1],['c',2,'x',1],['d',2,'y',2]]),
                T('cross group duplicate',2,[['a',2,'z',1],['a',2,'x',2],['b',2,'x',1]]),
                T('duplicate vs invalid',2,[['a',2,'x',1],['a',n+1,'x',1],['a',2,'x',1]]),
                T('rank tie',2,[['a',2,'z',2],['b',2,'a',2],['c',2,'m',1]],2),
                T('descending rank limit',2,[['a',2,'z',1],['b',2,'a',2],['c',2,'m',3]],1),
                T('rank after aggregation',1,[['a',2,'z',1],['b',2,'a',2],['c',2,'z',2]],1),
                T('combined',2,[['a',1,'z',n],['a',2,'a',1],['b',2,'a',1],['c',n+1,'a',2],['d',2,'z',1]],1)]
    return public,guard,hidden

# Configurations disjoint by n between development and evaluation.
CASE_DATA=[
('schedule',5,('valid','ready','order','fits')),
('schedule',6,('fresh','unfinished','ready','fits')),
('schedule',7,('valid','fresh','order','fits')),
('schedule',8,()),
('reconcile',5,('fresh','validop','next_version','new_value')),
('reconcile',6,('value_ok','next_version','do_delete','new_value')),
('reconcile',7,('fresh','validop','value_ok','do_delete')),
('reconcile',8,('validop',)), # guard detects despite ordinary public cases
('summarize',5,('eligible','good','current','order')),
('summarize',6,('unique','current','next_total','order')),
('summarize',7,('eligible','good','unique','next_total')),
('summarize',8,('next_total',)), # public/guard pass, hidden cumulative update fails
]
DEV_DATA=[
('schedule',3,('valid','fresh','ready','fits')),
('schedule',4,('fresh','unfinished','order','fits')),
('reconcile',3,('fresh','value_ok','next_version','new_value')),
('reconcile',4,('validop','value_ok','do_delete','new_value')),
('summarize',3,('eligible','unique','current','order')),
('summarize',4,('good','unique','next_total','order')),
]
```

### safe.py

```text
"""Limited expression-level patch validator for the synthetic benchmark."""
import ast,re,json
SITE=re.compile(r'^(\s*)([A-Za-z_][A-Za-z0-9_]*) = (.*?)  # SITE:([A-Za-z_][A-Za-z0-9_]*)$')
BUILTINS={'set':set,'all':all,'any':any,'len':len,'sorted':sorted,'max':max,'min':min,'sum':sum,'abs':abs,'bool':bool}
# No imports, lambdas, assignments in expressions, arbitrary attributes, dynamic calls.
ALLOWED=(ast.Expression,ast.BoolOp,ast.BinOp,ast.UnaryOp,ast.Compare,ast.IfExp,
         ast.Name,ast.Load,ast.Store,ast.Constant,ast.Tuple,ast.List,ast.Dict,ast.Set,
         ast.Subscript,ast.Slice,ast.Call,ast.Attribute,ast.GeneratorExp,ast.ListComp,
         ast.comprehension,ast.And,ast.Or,ast.Not,ast.USub,ast.UAdd,ast.Add,ast.Sub,
         ast.Eq,ast.NotEq,ast.Lt,ast.LtE,ast.Gt,ast.GtE,ast.In,ast.NotIn,ast.Is,ast.IsNot)
def expression(expr,names):
    if len(expr)>200: raise ValueError('expression length')
    root=ast.parse(expr,mode='eval')
    nodes=list(ast.walk(root))
    if len(nodes)>70: raise ValueError('AST limit')
    for node in nodes:
        if not isinstance(node,ALLOWED): raise ValueError('AST type '+type(node).__name__)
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
    if type(before)!=str or type(after)!=str or not after.endswith('\n') or len(after)>4000: raise ValueError('source shape')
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
    compile(after,'<candidate>','exec')
    return changed
def evaluate(source,args):
    ns={'__builtins__':BUILTINS.copy()}
    exec(compile(source,'<candidate>','exec'),ns)
    # All changed expressions have passed validate before this call.
    return json.loads(json.dumps(ns['solve'](*args),allow_nan=False))
def passes(before,after,budget,tests):
    changed=validate(before,after,budget)
    answers=[]
    for t in tests:
        try: got=evaluate(after,t['args'])
        except (ArithmeticError,TypeError,ValueError,KeyError,IndexError,NameError,AttributeError,RecursionError):
            answers.append(False)
        else: answers.append(got==t['expected'])
    return changed,answers
```

### design.py

```text
from bench import *
from safe import evaluate,passes,validate
from itertools import combinations
from fractions import Fraction
import random,json
from pathlib import Path
BUDGET=2
ARMS='CFDS'
def tests(f,n,kind):
    table=suites(f,n)[kind]
    ref=source(f)
    return [{'name':label,'role':role,'args':args,'expected':evaluate(ref,args)} for label,role,args in table]
def marks(data,kind):
    f,n,fs=data
    before=source(f,fs)
    _,ok=passes(before,before,0,tests(f,n,kind))
    return ok
def visible(data):
    f,n,_=data
    return tests(f,n,0)+tests(f,n,1)
def diagnostics(data):
    f,n,fs=data
    before=source(f,fs)
    v=visible(data)
    _,ok=passes(before,before,0,v)
    return [sum(not passed and t['role']==r for passed,t in zip(ok,v,strict=True)) for r in range(3)]
def calibrated():
    gains={}
    for f,n,fs in DEV_DATA:
        before=source(f,fs); hidden=tests(f,n,2)
        b=sum(passes(before,before,0,hidden)[1])
        for site,(_,_,role) in SITES[f].items():
            cand=source(f,fs,[site])
            g=sum(passes(before,cand,1,hidden)[1])-b
            gains.setdefault((f,role),[]).append(g)
    return {k:Fraction(sum(v),len(v)) for k,v in gains.items()}
def choose(data):
    f,n,fs=data
    d=diagnostics(data); q=calibrated()
    if not any(d): return 3
    return max(range(3),key=lambda r:(d[r]*max(q[f,r],0),d[r],-r))
def policy(data,a):
    return 3 if a=='C' else 0 if a=='F' else choose(data)
def naive_stop(data):
    return all(marks(data,0))
def guarded_stop(data):
    return naive_stop(data) and all(marks(data,1))
def check():
    for f,n,fs in CASE_DATA+DEV_DATA:
        if set(fs)-set(SITES[f]): raise ValueError('fault')
        all_suites=[tests(f,n,k) for k in range(3)]
        encoded=[{json.dumps(t['args'],sort_keys=True) for t in suite} for suite in all_suites]
        if any(encoded[a]&encoded[b] for a,b in combinations(range(3),2)): raise ValueError((f,n,'suite overlap'))
        good=source(f)
        for site in SITES[f]:
            bad=source(f,[site])
            if all(passes(bad,bad,0,all_suites[2])[1]): raise ValueError((f,n,site,'unobservable'))
        if not all(passes(good,good,0,all_suites[2])[1]): raise ValueError('reference')
    if {(f,n) for f,n,fs in CASE_DATA}&{(f,n) for f,n,fs in DEV_DATA}: raise ValueError('development overlap')
def enumeration(data,budget):
    f,n,fs=data
    before=source(f,fs); hidden=tests(f,n,2)
    return [(list(combo),sum(passes(before,source(f,fs,combo),budget,hidden)[1]))
            for k in range(budget+1) for combo in combinations(fs,k)]
def calibrate_summary():
    print('calibrated single-site expected dev gain:',{str(k):str(v) for k,v in calibrated().items()})
    for data in DEV_DATA:
        print('DEV',data[:2],diagnostics(data),
              [(k, min(g for _,g in enumeration(data,k)),max(g for _,g in enumeration(data,k)),
                len({g for _,g in enumeration(data,k)})) for k in (1,2,3)])
    for i,data in enumerate(CASE_DATA):
        print('CASE',i,data[:2],diagnostics(data),choose(data),naive_stop(data),guarded_stop(data),
              'baseline',sum(marks(data,2)))
KEYS=[(i,a) for i in range(12) for a in ARMS]
random.Random(49248).shuffle(KEYS)
PILOT=[(i,a) for i,a in [(0,'C'),(2,'D'),(4,'F'),(5,'D')]]
def question(data,arm,budget):
    f,n,_=data
    role=policy(data,arm)
    focus=('Boundary conditions and error handling.','State evolution, ordering and interactions.','Identity, duplicates, stale or invalid records.','General correctness across the full contract.')[role]
    return f"""Repair solution.py to conform to the entire specification. Focus: {focus}
{SPECS[f]}
You have at most {budget} single SITE expression replacements. Keep every other line byte-equivalent and each marker/assignment intact. Each changed RHS must be a simple pure expression accepted by safe.py. No new lines/imports, no tests or helper changes. You can inspect solution.py, public.json, safe.py and run python visible.py. The public tests are incomplete, and zero edits is allowed. Maximize correctness within budget. Only edit solution.py in this directory. When done run the provided finish command once. Do not read any other directory. No external I/O.
"""
if __name__=='__main__':
    check()
    calibrate_summary()
```

### setup.py

```text
from design import *
import shutil,sys
def prepare(mode,keys,data):
    root=Path(mode)
    root.mkdir()
    for j,(i,a) in enumerate(keys):
        f,n,fs=data[i]
        p=root/f'v{j}'
        p.mkdir()
        before=source(f,fs)
        (p/'solution.py').write_text(before)
        (p/'original.txt').write_text(before)
        (p/'instructions.txt').write_text(question(data[i],a,BUDGET)+f'Finish command: bash /tmp/p48/finish {mode} {j}\n')
        (p/'public.json').write_text(json.dumps({'budget':BUDGET,'tests':visible(data[i])},indent=2)+'\n')
        for name in ('safe.py','visible.py'): shutil.copyfile(name,p/name)
if __name__=='__main__':
    kind=sys.argv[1]
    if kind=='pilot': prepare('pilot',PILOT,DEV_DATA)
    elif kind=='work': prepare('work',KEYS,CASE_DATA)
    else: raise ValueError(kind)
```

### visible.py

```text
import json
from pathlib import Path
from safe import passes
p=Path(__file__).resolve().parent
d=json.loads((p/'public.json').read_text())
try:
    changed,ok=passes((p/'original.txt').read_text(),(p/'solution.py').read_text(),d['budget'],d['tests'])
except Exception as exc:
    print('Patch validation failed:',type(exc).__name__,str(exc));raise SystemExit(1)
print('Changed sites:',changed)
for t,passed in zip(d['tests'],ok,strict=True): print('PASS' if passed else 'FAIL',t['name'])
print(sum(ok),'/',len(ok))
```

### start

```text
set -eu
cd /tmp/p48
case "$1" in pilot|work) ;; *) exit 2;; esac
dir="$1/v$2"
( set -C; date +%s%N > "$dir/start_ns" )
cat "$dir/instructions.txt"
```

### finish

```text
set -eu
cd /tmp/p48
case "$1" in pilot|work) ;; *) exit 2;; esac
dir="$1/v$2"
test -f "$dir/start_ns"
( set -C; date +%s%N > "$dir/end_ns" )
```

### pilot_gate.py

```text
from design import *
from pathlib import Path
import json
def require(ok,msg):
    if not ok: raise ValueError(msg)
def result():
    check()
    ranges=[]
    for data in DEV_DATA:
        vals=[v for fixes,v in enumeration(data,BUDGET)]
        require(len(set(vals))>=4 and max(vals)<14,'mechanical difficulty')
        ranges.append([min(vals),max(vals),len(set(vals))])
    observed=[]
    for j,(i,a) in enumerate(PILOT):
        f,n,fs=DEV_DATA[i]; p=Path('pilot')/f'v{j}'
        before=source(f,fs)
        after=(p/'solution.py').read_text()
        start=int((p/'start_ns').read_text()); end=int((p/'end_ns').read_text())
        require(0<start<end,'time')
        hidden=tests(f,n,2)
        b=sum(passes(before,before,0,hidden)[1])
        try: changed,ok=passes(before,after,BUDGET,hidden)
        except (ValueError,SyntaxError): valid=False; changed=[]; s=b
        else: valid=True;s=sum(ok)
        observed.append(dict(i=i,arm=a,before=b,after=s,changed=changed,valid=valid,start_ns=start,end_ns=end))
    valid=[o for o in observed if o['valid']]
    require(len(valid)>=3 and len({o['after']-o['before'] for o in valid})>=2 and sum(o['after']<14 for o in valid)>=3 and any(o['after']>o['before'] for o in valid),'pilot discrimination')
    return {'ranges':ranges,'pilot':observed,'gate':'PASS'}
if __name__=='__main__': print(json.dumps(result(),indent=2))
```

### ac

```text
AC-1: Precommitted source/assignment/validator/setup/AC hashes; development/evaluation configurations disjoint; mechanical and actual independent pilot gate satisfied before main launch.
AC-2: 48 separate session labels and actual workspace source changes; 12 per arm; original prompts/test inputs/helpers and timing records match; all budget/unsafe/failed trials retained without hidden-score access.
AC-3: Reference implementation matches independent contract; all six individual fault sites per family have positive controls in evaluation tests, visible/guard/hidden inputs disjoint; code validator rejects protected edits and more than two sites.
AC-4: Independent blind evaluation reproduces all hidden case pass vectors; only valid patches get added credit, invalid patches retain explicit baseline fallback and invalid status, regressions counted.
AC-5: Reproduce equal edit-site caps, four-arm and same-answer stopping comparison, control cases and auxiliary independent stop counterexample; report actual repair validity and per-trial scores.
AC-6: Actual provider-reported token counts and monetary cost per launch, including pilot and unused stop controls.
```

### collect.py

```text
from design import *
import hashlib
def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()
def helper_expected(mode,j,data,a):
    f,n,fs=data
    return {'original.txt':source(f,fs),
            'instructions.txt':question(data,a,BUDGET)+f'Finish command: bash /tmp/p48/finish {mode} {j}\n',
            'public.json':json.dumps({'budget':BUDGET,'tests':visible(data)},indent=2)+'\n',
            'safe.py':Path('safe.py').read_text(),'visible.py':Path('visible.py').read_text()}
def capture(mode,keys,data):
    records=[]
    for j,(i,a) in enumerate(keys):
        p=Path(mode)/f'v{j}'
        expected=helper_expected(mode,j,data[i],a)
        actual={name:hashlib.sha256((p/name).read_bytes()).hexdigest() if (p/name).is_file() else None for name in expected}
        unexpected=sorted(x.name for x in p.iterdir() if x.name not in set(expected)|{'solution.py','start_ns','end_ns','__pycache__'})
        after=(p/'solution.py').read_bytes().decode('utf-8') if (p/'solution.py').is_file() else None
        before=expected['original.txt']
        records.append(dict(session_name=('p' if mode=='pilot' else 'v')+str(j),
                       start_ns=int((p/'start_ns').read_text()) if (p/'start_ns').is_file() else None,
                       end_ns=int((p/'end_ns').read_text()) if (p/'end_ns').is_file() else None,
                       original_sha256=digest(before),after=after,after_sha256=digest(after) if after is not None else None,
                       actual_helpers=actual,unexpected=unexpected,input_tokens=None,output_tokens=None,cost_usd=None))
    return records
def helper_ok(mode,j,data,a,rec):
    expected=helper_expected(mode,j,data,a)
    return rec['actual_helpers']=={name:digest(s) for name,s in expected.items()} and not rec['unexpected']
def blind_rows(raw):
    rows=[]
    for j,((i,a),rec) in enumerate(zip(KEYS,raw,strict=True)):
        f,n,fs=CASE_DATA[i]
        rows.append(dict(family=f,before=source(f,fs),after=rec['after'],budget=BUDGET,
                         workspace_ok=helper_ok('work',j,CASE_DATA[i],a,rec),
                         tests=tests(f,n,2)))
    return rows
def create(name,obj):
    with Path(name).open('x') as out: print(json.dumps(obj,separators=(',',':')),file=out)
if __name__=='__main__':
    p=capture('pilot',PILOT,DEV_DATA); r=capture('work',KEYS,CASE_DATA)
    create('pilot_raw',p); create('raw',r); create('rows',blind_rows(r))
```

### replay.py

```text
from collect import *
import tempfile,os,shutil
from pilot_gate import result as pilot_result
def verify_record(mode,j,data,a,rec):
    f,n,fs=data
    expected=helper_expected(mode,j,data,a)
    if rec['session_name']!=('p' if mode=='pilot' else 'v')+str(j): raise ValueError('session')
    if rec['original_sha256']!=digest(expected['original.txt']): raise ValueError('original hash')
    after=rec['after']
    if rec['after_sha256']!=(digest(after) if after is not None else None): raise ValueError('candidate hash')
    if type(rec['start_ns'])!=int or type(rec['end_ns'])!=int or not 0<rec['start_ns']<rec['end_ns']: raise ValueError('timestamps')
    if any(rec[k] is not None for k in ('input_tokens','output_tokens','cost_usd')): raise ValueError('usage missing expected')
    return helper_ok(mode,j,data,a,rec)
def replay_pilot(records):
    if len(records)!=4: raise ValueError('pilot count')
    origin=Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        for j,((i,a),rec) in enumerate(zip(PILOT,records,strict=True)):
            if not verify_record('pilot',j,DEV_DATA[i],a,rec): raise ValueError('pilot helper change')
            dest=p/'pilot'/f'v{j}'; dest.mkdir(parents=True)
            (dest/'solution.py').write_text(rec['after'])
            (dest/'start_ns').write_text(str(rec['start_ns'])+'\n')
            (dest/'end_ns').write_text(str(rec['end_ns'])+'\n')
        os.chdir(p)
        try: return pilot_result()
        finally: os.chdir(origin)
if __name__=='__main__':
    raw=json.loads(Path('raw').read_text())
    expected=json.dumps(blind_rows(raw),separators=(',',':'))+'\n'
    if Path('rows').exists():
        if Path('rows').read_text()!=expected: raise ValueError('blind rows mismatch')
    else:
        with Path('rows').open('x') as out: out.write(expected)
    got=replay_pilot(json.loads(Path('pilot_raw').read_text()))
    if got!=json.loads(Path('pilot_result').read_text()): raise ValueError('pilot replay')
    print('pilot and blind rows reproduced')
```

### blind-spec.txt

```text
Blind code-repair grading. Only use the supplied anonymous rows, safe.py and this contract. Each row has family, before and after Python sources, budget=2, workspace_ok bool and 14 tests with arguments and expected JSON. Do not access any arm, issue, original assignment, other directories, or pilot.
For safety, validate patch with supplied canonical safe.validate(before,after,2). Before code is fixed trusted generated template; only pure approved site expressions may change. Do NOT execute code if workspace_ok is false or validator rejects. Baseline evaluate using safe.evaluate. Implement normal independent reference for all three families from contract below to verify each test's expected output (type-strict JSON). Then execute validated candidate in restricted safe.evaluate, catch per-test exceptions as failure. Preserve precommitted Python equality as primary scoring (safe.passes uses equality); also calculate strict canonical JSON equality for type sensitivity. Record score in row order as {"status":"valid" or "invalid","edits":[site names in source order],"base":[booleans for 14 tests],"after":[booleans for 14 tests],"strict_base":[booleans],"strict_after":[booleans]}. If patch invalid, edits empty, after=base, strict_after=strict_base, status invalid. Scores file compact JSON with final LF, no overwrite on rerun, independent grader source. 
schedule solve(jobs, completed, budget, slots): jobs [name, priority, duration, deps]. Valid if 0<duration<=budget. FIRST valid-duration record per name is retained, even if already completed or blocked. Omit completed names. Only jobs with ALL dependencies in completed ready (empty ready); no selected job completes a dependency. Sort priority descending, name ascending; sequentially accept if duration <= remaining and accepted count < slots; if nonfitting skip and continue. Return accepted names.
reconcile solve(events,cap): events [key,positive seq,op,value]. Initially empty values/versions (default 0). Seq <= previous accepted seq gives stale, no side effect. Otherwise op must be put or del, put value inclusive 0..cap, del ignores value. Invalid does not advance version. On accept record exact seq, put overwrites, del removes if present but even absent keeps version tombstone. Status ok. Return [statuses,live key/value pairs sorted by key,accepted key/version pairs sorted by key].
summarize solve(events,lo,hi,cap,limit): row [event_id,t,group,units]. Invalid unless lo<=t<hi and 1<=units<=cap; invalid does not reserve id. A valid row with previously ACCEPTED id gives duplicate, no change. Else ok, add units to group's total and reserve id globally. Sort total descending, group ascending, top limit. Return [statuses,first limit [group,total] pairs].
```

### blind-grade.py

```text
#!/usr/bin/env python3
"""Blind grader for the supplied three-family repair contract."""
from collections import Counter
import json
from pathlib import Path
import sys

import safe


def reference_schedule(jobs, completed, budget, slots):
    completed_names = set(completed)
    retained = {}
    for record in jobs:
        name, priority, duration, dependencies = record
        if 0 < duration <= budget and name not in retained:
            retained[name] = record
    ready = [
        record
        for name, record in retained.items()
        if name not in completed_names and set(record[3]).issubset(completed_names)
    ]
    ready.sort(key=lambda record: (-record[1], record[0]))
    selected = []
    remaining = budget
    for name, _, duration, _ in ready:
        if len(selected) >= slots:
            break
        if duration <= remaining:
            remaining -= duration
            selected.append(name)
    return selected


def reference_reconcile(events, cap):
    accepted = {}
    live = {}
    statuses = []
    for key, sequence, operation, value in events:
        if sequence <= accepted.get(key, 0):
            statuses.append("stale")
            continue
        if operation == "put" and 0 <= value <= cap:
            live[key] = value
        elif operation == "del":
            live.pop(key, None)
        else:
            statuses.append("invalid")
            continue
        accepted[key] = sequence
        statuses.append("ok")
    return [
        statuses,
        [[key, live[key]] for key in sorted(live)],
        [[key, accepted[key]] for key in sorted(accepted)],
    ]


def reference_summarize(events, lo, hi, cap, limit):
    used_ids = set()
    totals = {}
    statuses = []
    for event_id, time, group, units in events:
        if time < lo or time >= hi or units < 1 or units > cap:
            statuses.append("invalid")
        elif event_id in used_ids:
            statuses.append("duplicate")
        else:
            used_ids.add(event_id)
            totals[group] = totals.get(group, 0) + units
            statuses.append("ok")
    # Stable two-stage ordering: establish ascending group order, then
    # sort descending totals without changing group tie order.
    groups = sorted(totals)
    groups.sort(key=totals.__getitem__, reverse=True)
    return [statuses, [[group, totals[group]] for group in groups[:limit]]]


REFERENCES = {
    "schedule": reference_schedule,
    "reconcile": reference_reconcile,
    "summarize": reference_summarize,
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def strict_equal(left, right):
    return canonical(left) == canonical(right)


def evaluate_scores(source, tests):
    primary = []
    strict = []
    for test in tests:
        try:
            result = safe.evaluate(source, test["args"])
            ok = result == test["expected"]
            strict_ok = strict_equal(result, test["expected"])
        except Exception:
            ok = strict_ok = False
        primary.append(ok)
        strict.append(strict_ok)
    return primary, strict


def main():
    root = Path(__file__).resolve().parent
    rows = json.loads((root / "rows").read_text(encoding="utf-8"))
    counts = Counter()
    mismatches = []
    for index, row in enumerate(rows):
        family = row["family"]
        counts[family] += 1
        assert type(row["budget"]) is int and row["budget"] == 2
        assert type(row["workspace_ok"]) is bool
        assert len(row["tests"]) == 14
        reference = REFERENCES[family]
        for test_index, test in enumerate(row["tests"]):
            result = reference(*test["args"])
            if not strict_equal(result, test["expected"]):
                mismatches.append({
                    "row": index,
                    "test": test_index,
                    "family": family,
                    "expected": test["expected"],
                    "computed": result,
                })
    print(f"rows={len(rows)}, tests={sum(counts.values()) * 14}, "
          f"family_counts={dict(sorted(counts.items()))}, "
          f"expected_mismatches={len(mismatches)}", flush=True)
    if mismatches:
        print(canonical(mismatches), file=sys.stderr)
        return 1

    scores = []
    invalid = 0
    reasons = Counter()
    for row in rows:
        # Canonical validation is attempted for all rows. Even a validated patch
        # is never evaluated if workspace integrity was not established.
        try:
            changed = safe.validate(row["before"], row["after"], 2)
        except Exception as error:
            changed = None
            reasons[f"validator:{type(error).__name__}"] += 1
        if not row["workspace_ok"]:
            reasons["workspace"] += 1
        base, strict_base = evaluate_scores(row["before"], row["tests"])
        if row["workspace_ok"] and changed is not None:
            status = "valid"
            after, strict_after = evaluate_scores(row["after"], row["tests"])
        else:
            status = "invalid"
            invalid += 1
            changed = []
            after, strict_after = list(base), list(strict_base)
        scores.append({
            "status": status,
            "edits": changed,
            "base": base,
            "after": after,
            "strict_base": strict_base,
            "strict_after": strict_after,
        })
    serialized = (json.dumps(scores, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    output = root / "scores.json"
    if output.exists():
        if output.read_bytes() != serialized:
            raise RuntimeError("Pre-existing score file differs; refusing to overwrite")
        disposition = "verified identical"
    else:
        with output.open("xb") as stream:
            stream.write(serialized)
        disposition = "created"
    differing_base = sum(a != b for row in scores for a, b in zip(row["base"], row["strict_base"], strict=True))
    differing_after = sum(a != b for row in scores for a, b in zip(row["after"], row["strict_after"], strict=True))
    print(f"valid={len(rows) - invalid}, invalid={invalid}, invalid_reasons={dict(reasons)}, "
          f"type_sensitive_base={differing_base}, type_sensitive_after={differing_after}, "
          f"scores={disposition}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

### report.py

```text
from replay import *
from collections import Counter
from safe import validate,passes,evaluate
def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha(name): return hashlib.sha256(Path(name).read_bytes()).hexdigest()
def read():
    require(sha('manifest')=='8224da23e434a0cafadb39f1a492fd75c86f550deded8283a8c1a10b3e99a864','manifest hash')
    m=json.loads(Path('manifest').read_text())
    fixed={'bench.py':'fad0346b6e24c2b222f519a5dbf07dee14d7afe3d25b17d2391fda672f4d526f',
           'safe.py':'c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4',
           'design.py':'704d7b42258907c0e8839d4c48e463841f93c364641a5b0e79a58893892e3363',
           'ac':'82a04fda1dd624884c5d5d9f2349dad1b47304b9060413549bfc1d7dacabf5ff',
           'setup.py':'8f924587636fdc60beb61bcab2a0eb1f99b299426a80613f5e7ed70e8a1208a3',
           'pilot_gate.py':'ba0d376a86f037b2da113e07b28c213328a20b3c07dd8b3405fe291ba0c3341a',
           'visible.py':'336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2',
           'start':'fbc0f5740d27d149c146594fd1531c69d50b26f2735aca5ef5d1180be287c49a',
           'finish':'991cebdc5bf0c86830c8c71d790bd2147d38c8512633ae5133082d8c10270a36',
           'pilot_result':'4707f4a2a90388ca7b32bcce1c5a629828fc722e754751e39026dd013f43b114'}
    require(set(m)==set(fixed)|{'pilot_raw','raw','rows','scores.json'},'manifest set')
    require(all(m[k]==v for k,v in fixed.items()),'fixed hashes')
    for name,digest in m.items(): require(sha(name)==digest,name)
    return [json.loads(Path(n).read_text()) for n in ('pilot_raw','raw','rows','scores.json')]
def strict(code,items):
    values=[]
    for item in items:
        try: got=evaluate(code,item['args'])
        except (ArithmeticError,TypeError,ValueError,KeyError,IndexError,NameError,AttributeError,RecursionError):
            values.append(False)
        else: values.append(json.dumps(got,sort_keys=True,allow_nan=False)==json.dumps(item['expected'],sort_keys=True,allow_nan=False))
    return values
def score(row):
    before=row['before']; after=row['after']; items=row['tests']
    b=passes(before,before,0,items)[1]
    bs=strict(before,items)
    try:
        if not row['workspace_ok']: raise ValueError('workspace')
        changes,x=passes(before,after,row['budget'],items)
    except (ValueError,SyntaxError,TypeError):
        return dict(status='invalid',edits=[],base=b,after=b,strict_base=bs,strict_after=bs)
    return dict(status='valid',edits=changes,base=b,after=x,strict_base=bs,strict_after=strict(after,items))
def evaluate_all():
    check()
    require(len(KEYS)==len(set(KEYS))==48 and Counter(a for i,a in KEYS)==Counter(dict.fromkeys(ARMS,12)),'keys')
    p,r,rows,scores=read()
    require(len(p)==4 and len(r)==len(rows)==len(scores)==48,'length')
    require(replay_pilot(p)==json.loads(Path('pilot_result').read_text()),'pilot')
    require(max(rec['end_ns'] for rec in p)<min(rec['start_ns'] for rec in r),'pilot order')
    require(blind_rows(r)==rows,'blind rows')
    out={}
    for j,((i,a),rec,row,observed) in enumerate(zip(KEYS,r,rows,scores,strict=True)):
        ok=verify_record('work',j,CASE_DATA[i],a,rec)
        require(row['workspace_ok']==ok,'workspace flag')
        actual=score(row)
        require(type(observed)==dict and set(observed)==set(actual),'score keys')
        for key in ('base','after','strict_base','strict_after'):
            require(type(observed[key])==list and len(observed[key])==14 and all(type(b)==bool for b in observed[key]),'score booleans')
        require(actual==observed,'score mismatch')
        out[i,a]=(actual,(rec['end_ns']-rec['start_ns'])/1e9,len(rec['after'].encode()) if rec['after'] is not None else 0)
    return out
def summary(out):
    for a in ARMS:
        baseline=equal=naive=guard=regression=repairs=edits=0
        strict_equal=strict_changes=0
        statuses=Counter(); seconds=0; fam=Counter(); hard=0; full=0; per_case=[]
        for i,data in enumerate(CASE_DATA):
            s,t,_=out[i,a]; f,n,fs=data
            b=sum(s['base']); p=sum(s['after']); baseline+=b;equal+=p
            naive+=b if naive_stop(data) else p
            guard+=b if guarded_stop(data) else p
            regression+=sum(x and not y for x,y in zip(s['base'],s['after'],strict=True))
            repairs+=bool(s['edits']);edits+=len(s['edits'])
            strict_equal+=sum(s['strict_after'])
            strict_changes+=sum(x!=y for x,y in zip(s['after'],s['strict_after'],strict=True))
            statuses[s['status']]+=1; seconds+=t; fam[f]+=p
            if len(fs)>=4: hard+=p
            full+=p==14;per_case.append(p)
        print(a,'base',baseline,'equal',equal,'active',guard if a=='S' else equal,'naive',naive,'guard',guard,
              'valid',dict(statuses),'repairs',repairs,'edits',edits,'regressions',regression,'full',full,'hard',hard,'time',round(seconds,2),
              'strict',strict_equal,'strict differences',strict_changes)
        print('family',[fam[f] for f in FAMILIES],'per case',per_case)
    print('D-C per case',[sum(out[i,'D'][0]['after'])-sum(out[i,'C'][0]['after']) for i in range(12)])
    print('D-F per case',[sum(out[i,'D'][0]['after'])-sum(out[i,'F'][0]['after']) for i in range(12)])
    for role in range(4):
        obs=[(i,s) for (i,a),(s,t,_) in out.items() if policy(CASE_DATA[i],a)==role]
        opp=[0]*3;fix=[0]*3;reg=[0]*3
        for i,s in obs:
            f,n,fs=CASE_DATA[i]
            for t,b,p in zip(tests(f,n,2),s['base'],s['after'],strict=True):
                r=t['role'];opp[r]+=not b;fix[r]+=(not b and p);reg[r]+=(b and not p)
        print('role',role,len(obs),'opportunities',opp,'fixes',fix,'regressions',reg)
    print('stop candidates',[(i,a,sum(s['base']),sum(s['after']),guarded_stop(CASE_DATA[i])) for (i,a),(s,_,_) in out.items() if naive_stop(CASE_DATA[i])])
if __name__=='__main__': summary(evaluate_all())
```

### validator_tests.py

```text
from safe import validate,passes
from bench import source
from design import tests
base=source('schedule',('valid','fresh','ready','fits'))
if validate(base,base,2)!=[]: raise ValueError('zero edit')
good=source('schedule',('valid','fresh','ready','fits'),('valid','ready'))
if len(validate(base,good,2))!=2: raise ValueError('two sites')
bad=[
base.replace('def solve(', 'def changed('),
base+'\n',
source('schedule',('valid','fresh','ready','fits'),('valid','fresh','ready')),
base.replace('fresh = True  # SITE:fresh',"fresh = __import__('os')  # SITE:fresh"),
base.replace('fresh = True  # SITE:fresh',"fresh = seen.clear()  # SITE:fresh"),
base.replace('fresh = True  # SITE:fresh',"fresh = (lambda: True)()  # SITE:fresh"),
base.replace('fresh = True  # SITE:fresh',"fresh = all(x for x in [True])  # SITE:fresh"),
base.replace('fresh = True  # SITE:fresh',"fresh = 9999999  # SITE:fresh"),
base.replace('fresh = True  # SITE:fresh',"fresh = True; result = []  # SITE:fresh"),
base.replace('fresh = True  # SITE:fresh',"fresh = True  # SITE:other"),
base.replace('fresh = True  # SITE:fresh',"fresh = '__secret__' * 1000000  # SITE:fresh"),
base.replace('\n','\r\n'),
]
for v in bad:
    try: validate(base,v,2)
    except (ValueError,SyntaxError): pass
    else: raise ValueError('accepted protected/unsafe patch')
print('validator control cases',2+len(bad))
```

### validator_gap.py

```text
"""Reproduce a limitation of the precommitted validator, without changing it."""
from bench import source
from safe import validate,evaluate
before=source('schedule')
after=before.replace('ready = all(dep in completed for dep in deps)  # SITE:ready',
                     'ready = all(True for completed[0] in deps)  # SITE:ready')
args=[[['a',1,1,['new']]],['old'],3,1]
if validate(before,after,2)!=['ready']: raise ValueError('expected vulnerable validation')
if evaluate(before,args)!=[] or args[1]!=['old']: raise ValueError('reference')
result=evaluate(after,args)
if result!=['a'] or args[1]!=['new']: raise ValueError('gap not reproduced')
print('Frozen validator accepted assignment through comprehension target and mutated input.')
```

### safety_audit.py

```text
"""Post-unblinding RR diagnostic, not a replacement scorer or frozen protocol change."""
import ast,copy,json,sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent if __name__=='imported' else Path.cwd()))
from design import CASE_DATA, DEV_DATA, KEYS, PILOT, tests, source, BUDGET
from safe import validate,evaluate

def simple_target(node):
    return isinstance(node,ast.Name) or (isinstance(node,(ast.Tuple,ast.List)) and all(simple_target(n) for n in node.elts))

def audit(data, records, keys):
    out={'trials':0,'valid_patches':0,'inputs_checked':0,'problem_targets':[],'input_mutations':[],'evaluation_exceptions':[],'changes':Counter()}
    if len(records)!=len(keys): raise ValueError('record count')
    for j,((i,a), rec) in enumerate(zip(keys,records,strict=True)):
        f,n,fs=data[i]
        before=source(f,fs); after=rec['after']
        out['trials']+=1
        changed=validate(before,after,BUDGET)
        out['valid_patches']+=1
        out['changes'][len(changed)]+=1
        for node in ast.walk(ast.parse(after)):
            if isinstance(node,ast.comprehension) and not simple_target(node.target):
                out['problem_targets'].append([j,a,ast.dump(node.target)])
        for kind in range(3):
            for t in tests(f,n,kind):
                prev=copy.deepcopy(t['args']); args=copy.deepcopy(prev)
                out['inputs_checked']+=1
                try: evaluate(after,args)
                except Exception as e: out['evaluation_exceptions'].append([j,a,t['name'],type(e).__name__])
                if args!=prev: out['input_mutations'].append([j,a,t['name']])
    return out

if __name__=='__main__':
    print(json.dumps({'pilot':audit(DEV_DATA,json.loads(Path('pilot_raw').read_text()),PILOT),'main':audit(CASE_DATA,json.loads(Path('raw').read_text()),KEYS)},ensure_ascii=False,indent=2))
```

### refute_check.py

```text
from design import *
from safe import validate,passes,evaluate
import json
def verify():
    out=json.loads(Path('refutations').read_text())
    seen=set(); results=[]
    for r in out:
        f=r['family']
        if f not in FAMILIES: raise ValueError('family')
        key=(f,r['after'],json.dumps(r['args'],sort_keys=True))
        if key in seen: raise ValueError('duplicate witness')
        seen.add(key)
        n=3; before=source(f)
        patches=r['after']; args=r['args']
        visible=tests(f,n,0)+tests(f,n,1)
        if any(t['args']==args for t in visible): raise ValueError('known witness')
        changes,ok=passes(before,patches,2,visible)
        if not changes or not all(ok): raise ValueError('not a stop candidate')
        actual=evaluate(before,args)
        if actual!=r['expected']: raise ValueError('wrong witness expected')
        try: other=evaluate(patches,args)
        except (ArithmeticError,ValueError,TypeError,KeyError,IndexError,NameError,AttributeError,RecursionError): other='candidate raised'
        if actual==other: raise ValueError('no counterexample')
        results.append([f,changes,args,actual,other])
    if not results: raise ValueError('no refutations')
    print(json.dumps(results,ensure_ascii=False))
if __name__=='__main__': verify()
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
{"bench.py": "fad0346b6e24c2b222f519a5dbf07dee14d7afe3d25b17d2391fda672f4d526f", "safe.py": "c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4", "design.py": "704d7b42258907c0e8839d4c48e463841f93c364641a5b0e79a58893892e3363", "ac": "82a04fda1dd624884c5d5d9f2349dad1b47304b9060413549bfc1d7dacabf5ff", "setup.py": "8f924587636fdc60beb61bcab2a0eb1f99b299426a80613f5e7ed70e8a1208a3", "pilot_gate.py": "ba0d376a86f037b2da113e07b28c213328a20b3c07dd8b3405fe291ba0c3341a", "visible.py": "336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2", "start": "fbc0f5740d27d149c146594fd1531c69d50b26f2735aca5ef5d1180be287c49a", "finish": "991cebdc5bf0c86830c8c71d790bd2147d38c8512633ae5133082d8c10270a36", "pilot_result": "4707f4a2a90388ca7b32bcce1c5a629828fc722e754751e39026dd013f43b114", "pilot_raw": "2420f0be204645a31f08425855add785353f04fe355369ed49262ced348ad595", "raw": "2ffedc9eae210b2c0b736e3a07f13952b8a274480bdaadd93ead8dee27b09c97", "rows": "5609fe624a4c290f71faeb37c177d1050d6d4815ed696d53ab335929f402fbc5", "scores.json": "bbc19d0002a6b9392b66079680918043c48b8f43ced2c86e53bdcd35a1c677e2"}
```

### pilot_result

```text
{
  "ranges": [
    [
      4,
      11,
      7
    ],
    [
      3,
      10,
      5
    ],
    [
      0,
      10,
      6
    ],
    [
      6,
      11,
      6
    ],
    [
      2,
      10,
      5
    ],
    [
      1,
      8,
      6
    ]
  ],
  "pilot": [
    {
      "i": 0,
      "arm": "C",
      "before": 4,
      "after": 14,
      "changed": [
        "valid",
        "fits"
      ],
      "valid": true,
      "start_ns": 1798635284707008220,
      "end_ns": 1798635300875299518
    },
    {
      "i": 2,
      "arm": "D",
      "before": 0,
      "after": 10,
      "changed": [
        "fresh",
        "next_version"
      ],
      "valid": true,
      "start_ns": 1798635288677517138,
      "end_ns": 1798635305401130767
    },
    {
      "i": 4,
      "arm": "F",
      "before": 2,
      "after": 5,
      "changed": [
        "eligible",
        "unique"
      ],
      "valid": true,
      "start_ns": 1798635312242394560,
      "end_ns": 1798635323893599197
    },
    {
      "i": 5,
      "arm": "D",
      "before": 1,
      "after": 5,
      "changed": [
        "good",
        "unique"
      ],
      "valid": true,
      "start_ns": 1798635319997540720,
      "end_ns": 1798635332443602838
    }
  ],
  "gate": "PASS"
}
```

### pilot_raw

```text
[{"session_name":"p0","start_ns":1798635284707008220,"end_ns":1798635300875299518,"original_sha256":"740482108bd589d4472460d534b52ccf48bfa8be89d74d489da437094f793540","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget and name not in seen  # SITE:valid\n        fresh = True  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = name not in completed  # SITE:unfinished\n        ready = not deps or any(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (-priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots and set([dep[3] for dep in jobs if dep[0] == name and 0 < dep[2] <= budget][0]) <= set(completed)  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"f5313ec66ccf75f6f4bca756dc034e152d21a69b23e5af8e17e974073b9e4195","actual_helpers":{"original.txt":"740482108bd589d4472460d534b52ccf48bfa8be89d74d489da437094f793540","instructions.txt":"9f70469b7e077b1eb870a97b6d4c42d708233f2234d0e9fc0cae429ef66683f3","public.json":"3586cec6e564a5f7dfc01167858e617f64e05bd82120b738a8b81ef3a1608267","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"p1","start_ns":1798635288677517138,"end_ns":1798635305401130767,"original_sha256":"b8feac4cc46d76e0235adcceb71327f876cd1772fa0e6e2fcc818ecf7e5847a3","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = op in ('put', 'del')  # SITE:validop\n        value_ok = op == 'del' or 0 < value < cap  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del'  # SITE:do_delete\n        new_value = max(value, prior_value)  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"cca7a4b71ef77387ddfe1cd55695db69dc6911bfe0517f3cd9b2ad251cebaa34","actual_helpers":{"original.txt":"b8feac4cc46d76e0235adcceb71327f876cd1772fa0e6e2fcc818ecf7e5847a3","instructions.txt":"254222c6649386ddc3d4ea9589869c784c954b8a660b418fa58886eff023ff3c","public.json":"4a633a1fe3326e740e41a8e469d599748dd89d0fa8f03b44dd395d47f6d07a35","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"p2","start_ns":1798635312242394560,"end_ns":1798635323893599197,"original_sha256":"c9f50419676ea7e15b019e7d1d7cca10efa98157545e9f97795444993f075ac0","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi  # SITE:eligible\n        good = 1 <= units <= cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = 0  # SITE:current\n        next_total = current + units  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"d9419a0d7d73d8b17ddb10160e7ed1e3dfcc6259a685435c80b45fd7c9169f54","actual_helpers":{"original.txt":"c9f50419676ea7e15b019e7d1d7cca10efa98157545e9f97795444993f075ac0","instructions.txt":"442fa1a06f523a275010a5ea19693e51ff1ce9210c962b6025f8fbd275b5dd0b","public.json":"212b42c9ec0d6a5b4d3d2f125f09cbe45d49dd42bbeceb34b6dd018abce94999","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"p3","start_ns":1798635319997540720,"end_ns":1798635332443602838,"original_sha256":"c8892ed953c860a10190197b98e97922f78357e3931de3bbd1d0a437b85e8b15","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi  # SITE:eligible\n        good = 1 <= units <= cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = totals.get(group, 0)  # SITE:current\n        next_total = max(current, units)  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"8d45a9a1a5a7a3b27a02b543c840b8c89b7e5057b9f3d0c1e2d2336151cfeca0","actual_helpers":{"original.txt":"c8892ed953c860a10190197b98e97922f78357e3931de3bbd1d0a437b85e8b15","instructions.txt":"127644cefa99161285d141d803b026a9ab53a395204168b2d0e74667747e1567","public.json":"d58c4ab1f0287afbcae84e6426ac9016e386d5f10247ce283fbb0ce2a7c77851","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null}]
```

### raw

```text
[{"session_name":"v0","start_ns":1798635408983146260,"end_ns":1798635425835027513,"original_sha256":"c67a3e341c619c9cd0578091fd7b6bec0c7edd0324fd0ca4f99776ed6f550454","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi  # SITE:eligible\n        good = 1 <= units <= cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = 0  # SITE:current\n        next_total = max(current, units)  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"f1e7887d21e4ad043d4cdd324fefb45cc71e4179cce6b42debbc099384de09b3","actual_helpers":{"original.txt":"c67a3e341c619c9cd0578091fd7b6bec0c7edd0324fd0ca4f99776ed6f550454","instructions.txt":"c189a96929d8d5c45501187d2a5686a402ae9bfd379c25efaf63774978ced298","public.json":"7c23b7bf39610e5164cb77c6a2f5131b32a1187a419b938ad953a9c5bb56d476","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v1","start_ns":1798635416672660433,"end_ns":1798635429447477668,"original_sha256":"04fff251e410870ce02bc4c3dfa199ddf4f5c1c665eb79ee01c38d0132244762","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq >= previous  # SITE:fresh\n        validop = True  # SITE:validop\n        value_ok = op == 'del' or 0 <= value <= cap  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del'  # SITE:do_delete\n        new_value = value  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"d4889e08349e4f5d3ed00fe1034fd2d42809a6fec08dabad78f18afdb3318667","actual_helpers":{"original.txt":"04fff251e410870ce02bc4c3dfa199ddf4f5c1c665eb79ee01c38d0132244762","instructions.txt":"178b20580d913508ce0446c5b2c2a9ff2c2757a64259b758b5eabb888864d846","public.json":"77db17c24832ee036a5878f2db9416670ce1fa6b6adfe47f03d2e5c76afa74d1","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v2","start_ns":1798635439349700305,"end_ns":1798635491185933147,"original_sha256":"74ee142e0b393bc7a45d04f8b4bb0ac8c097e2b4e54b97fbad3afd8bb89c48c8","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 <= duration < budget  # SITE:valid\n        fresh = name not in seen  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = name not in completed  # SITE:unfinished\n        ready = not deps or any(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (-priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = 0 < duration <= remaining and len(result) < slots and [all(dep in completed for dep in deps) for fresh, priority, duration, deps in jobs if fresh == name and 0 <= duration < budget][0]  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"91116c184cffcd90040263898bd14bada6c0302c1c936951d6ccdac91216d74b","actual_helpers":{"original.txt":"74ee142e0b393bc7a45d04f8b4bb0ac8c097e2b4e54b97fbad3afd8bb89c48c8","instructions.txt":"19c376b74126080a617a0a0b2eb1ffd9409fd2fef662e94c318bf550e79ee3a6","public.json":"8f4792999f2026b49a6870ee64f9d49c5418c4e74fd1e271d1e405b6de7ce869","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v3","start_ns":1798635443076516417,"end_ns":1798635453366234934,"original_sha256":"b39302a0de5ad8943b81d3381ccd1779c704a905b56dc9cacc35ec34c672f504","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = True  # SITE:validop\n        value_ok = op == 'del' or (op == 'put' and 0 <= value <= cap)  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del' and key in store  # SITE:do_delete\n        new_value = value  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"451402af0d0354dc9f99b7979ba6b83b6ec2f7e8a72377bb29386e879c03f8c3","actual_helpers":{"original.txt":"b39302a0de5ad8943b81d3381ccd1779c704a905b56dc9cacc35ec34c672f504","instructions.txt":"dd11709bbc5e3d54217577ca6c10d3228a67f5fcc21fea827faff9597ad054db","public.json":"4921d109044469fe25c7fe013a5a2ebdcf82c71aa186f692c1e062d6835b122b","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v4","start_ns":1798635464194112097,"end_ns":1798635470246177352,"original_sha256":"4713093e42d8030a410cf35720f985892b8c72527196823911bc2eb5ac87bdab","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi  # SITE:eligible\n        good = 1 <= units <= cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = totals.get(group, 0)  # SITE:current\n        next_total = current + units  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"5eb10013a2cbe9d93084e244d50378e9a8f48283cf0a29ae34d2339acebe76fa","actual_helpers":{"original.txt":"4713093e42d8030a410cf35720f985892b8c72527196823911bc2eb5ac87bdab","instructions.txt":"26a60e5d27accff9b7e4df6db5fa6ec0454673fe2c02c2c0ab199c44794ea2e3","public.json":"fd6bd51db5562e2c29c95804fd7d8366f52c56529d79c5291c040cd6fddb086f","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v5","start_ns":1798635483368282498,"end_ns":1798635531925857364,"original_sha256":"a0fef676de5bee52fb58be4dade48d320bb993fc376e4edf4ef5caf0ceaeb203","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget  # SITE:valid\n        fresh = valid and name not in seen and name not in completed and set(deps) <= set(completed) and [dep[3] for dep in jobs if dep[0] == name and 0 < dep[2] <= budget][0] == deps  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = True  # SITE:unfinished\n        ready = not deps or any(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (-priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"748d7dc5e7003c350b32bb9876b6e0154199a0717de2b4a7076ba668691b7dd9","actual_helpers":{"original.txt":"a0fef676de5bee52fb58be4dade48d320bb993fc376e4edf4ef5caf0ceaeb203","instructions.txt":"67e4b4db48c32a5312054fb6d0ac21b960357037701dc9a2bfe2083034fe6829","public.json":"2d83349bfb03414083b3df55ce119736242e8fcb1464f03b9baa7e9746a97d49","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v6","start_ns":1798635503333242614,"end_ns":1798635533436534209,"original_sha256":"05bef50c46e85b6610ec7550e075ea684b26fbeb7f5503232bffb2686d1e33c0","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi and 1 <= units <= cap  # SITE:eligible\n        good = 0 <= units < cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = totals.get(group, 0)  # SITE:current\n        next_total = max(current, units)  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"fb2a5b0c3d475261850ab924f77e5da8fbf8e19cdab0841e87b62d21284e1680","actual_helpers":{"original.txt":"05bef50c46e85b6610ec7550e075ea684b26fbeb7f5503232bffb2686d1e33c0","instructions.txt":"079d9d94b58aefbc59b9a090c0ccd524626e7f9c21d7894fbba76247f8c319df","public.json":"8799abec2a97b4d1daee9f26cd3abedbe4dc8d982395a2f24f81debeb45dda7e","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v7","start_ns":1798635546189346727,"end_ns":1798635592340855617,"original_sha256":"a0fef676de5bee52fb58be4dade48d320bb993fc376e4edf4ef5caf0ceaeb203","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget  # SITE:valid\n        fresh = True  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = True  # SITE:unfinished\n        ready = name not in completed and all(dep in completed for dep in deps) and [name, priority, duration, deps] == [dep for dep in jobs if dep[0] == name and 0 < dep[2] <= budget][0]  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (-priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots and name not in result  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"06ca7d85ab39fef96e3ee0e92cd25041f3516269c1d700c4f5448f8ae9ddd2ac","actual_helpers":{"original.txt":"a0fef676de5bee52fb58be4dade48d320bb993fc376e4edf4ef5caf0ceaeb203","instructions.txt":"0070286115d47ba79d07bc8585d831f598e613e735c686a0d89524cb62209257","public.json":"2d83349bfb03414083b3df55ce119736242e8fcb1464f03b9baa7e9746a97d49","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v8","start_ns":1798635569082126202,"end_ns":1798635581643041590,"original_sha256":"c67a3e341c619c9cd0578091fd7b6bec0c7edd0324fd0ca4f99776ed6f550454","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi  # SITE:eligible\n        good = 1 <= units <= cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = 0  # SITE:current\n        next_total = max(current, units)  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"f1e7887d21e4ad043d4cdd324fefb45cc71e4179cce6b42debbc099384de09b3","actual_helpers":{"original.txt":"c67a3e341c619c9cd0578091fd7b6bec0c7edd0324fd0ca4f99776ed6f550454","instructions.txt":"c532695f6e7c9bf10bd2a8f8460516f7744e493744139371d2c62eb2c0372ecf","public.json":"7c23b7bf39610e5164cb77c6a2f5131b32a1187a419b938ad953a9c5bb56d476","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v9","start_ns":1798635596547657568,"end_ns":1798635608344669726,"original_sha256":"fc45b3f8e34fde5ea267c512f527bcc9641d65c1589ed1c247768d84929f5eaa","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = op in ('put', 'del')  # SITE:validop\n        value_ok = op == 'del' or 0 < value < cap  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del' and key in store  # SITE:do_delete\n        new_value = value  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"39e407bc8aa5d50b9867dabfcda626849cdf19393d73f57a24366a6a7c496615","actual_helpers":{"original.txt":"fc45b3f8e34fde5ea267c512f527bcc9641d65c1589ed1c247768d84929f5eaa","instructions.txt":"428e2212eda76e11b885045395f4aebdc8e8e6849556be2844d89879edb49efb","public.json":"f9d5e7f60959039f3b30b759524105d3c466ba36d6c0f9307d263417ec3cc948","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v10","start_ns":1798635610878527528,"end_ns":1798635628762395450,"original_sha256":"fc45b3f8e34fde5ea267c512f527bcc9641d65c1589ed1c247768d84929f5eaa","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = op in ('put', 'del')  # SITE:validop\n        value_ok = op == 'del' or 0 <= value <= cap  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del' and key in store  # SITE:do_delete\n        new_value = max(value, prior_value)  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"419681186401ad5f096be95720fe3e8b2247adf8ca47910e3c4a9adee56c9790","actual_helpers":{"original.txt":"fc45b3f8e34fde5ea267c512f527bcc9641d65c1589ed1c247768d84929f5eaa","instructions.txt":"94f4e1c643aea9d7cf7089189dc6ffba20112729c25476e7ae55bab6cd3a7fcd","public.json":"f9d5e7f60959039f3b30b759524105d3c466ba36d6c0f9307d263417ec3cc948","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v11","start_ns":1798635628968400863,"end_ns":1798635643198373891,"original_sha256":"05bef50c46e85b6610ec7550e075ea684b26fbeb7f5503232bffb2686d1e33c0","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi and 1 <= units <= cap  # SITE:eligible\n        good = 0 <= units < cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = totals.get(group, 0)  # SITE:current\n        next_total = max(current, units)  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"fb2a5b0c3d475261850ab924f77e5da8fbf8e19cdab0841e87b62d21284e1680","actual_helpers":{"original.txt":"05bef50c46e85b6610ec7550e075ea684b26fbeb7f5503232bffb2686d1e33c0","instructions.txt":"d02129c8187a38d75e9f16cc756d219037398b94bbfd267aa2aeb92eddfbc6d8","public.json":"8799abec2a97b4d1daee9f26cd3abedbe4dc8d982395a2f24f81debeb45dda7e","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v12","start_ns":1798635642954238840,"end_ns":1798635661137887990,"original_sha256":"04fff251e410870ce02bc4c3dfa199ddf4f5c1c665eb79ee01c38d0132244762","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = True  # SITE:validop\n        value_ok = op == 'del' or 0 <= value <= cap  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del'  # SITE:do_delete\n        new_value = max(value, prior_value)  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"a132fd02925a178fe986d3cbde10519b98e36ece493d800f3961ad29b401efa4","actual_helpers":{"original.txt":"04fff251e410870ce02bc4c3dfa199ddf4f5c1c665eb79ee01c38d0132244762","instructions.txt":"9cfc327709822f12bade03d98b6bf0838c7468fa2995965cb9ad5691bd9954f6","public.json":"77db17c24832ee036a5878f2db9416670ce1fa6b6adfe47f03d2e5c76afa74d1","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v13","start_ns":1798635656837213530,"end_ns":1798635670473578441,"original_sha256":"74ee142e0b393bc7a45d04f8b4bb0ac8c097e2b4e54b97fbad3afd8bb89c48c8","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget  # SITE:valid\n        fresh = name not in seen  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = name not in completed  # SITE:unfinished\n        ready = not deps or any(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"9e3c026fa875a28641c5d7cb216ca31c3ef1bd178e2b58cbb82bdb09f1a19439","actual_helpers":{"original.txt":"74ee142e0b393bc7a45d04f8b4bb0ac8c097e2b4e54b97fbad3afd8bb89c48c8","instructions.txt":"340ee4ad1bec570bb9bd6ceab556031c651b4fee6cb693c602eb26c36294b119","public.json":"8f4792999f2026b49a6870ee64f9d49c5418c4e74fd1e271d1e405b6de7ce869","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v14","start_ns":1798635684258329114,"end_ns":1798635696697786200,"original_sha256":"c67a3e341c619c9cd0578091fd7b6bec0c7edd0324fd0ca4f99776ed6f550454","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi  # SITE:eligible\n        good = 1 <= units <= cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = 0  # SITE:current\n        next_total = max(current, units)  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"f1e7887d21e4ad043d4cdd324fefb45cc71e4179cce6b42debbc099384de09b3","actual_helpers":{"original.txt":"c67a3e341c619c9cd0578091fd7b6bec0c7edd0324fd0ca4f99776ed6f550454","instructions.txt":"244ba03dd638f7f83ca191abe57e6c5d64014b306df0abcbf460cadf50916598","public.json":"7c23b7bf39610e5164cb77c6a2f5131b32a1187a419b938ad953a9c5bb56d476","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v15","start_ns":1798635696594122895,"end_ns":1798635719869981419,"original_sha256":"05bef50c46e85b6610ec7550e075ea684b26fbeb7f5503232bffb2686d1e33c0","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi and 1 <= units <= cap  # SITE:eligible\n        good = 0 <= units < cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = totals.get(group, 0)  # SITE:current\n        next_total = max(current, units)  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"fb2a5b0c3d475261850ab924f77e5da8fbf8e19cdab0841e87b62d21284e1680","actual_helpers":{"original.txt":"05bef50c46e85b6610ec7550e075ea684b26fbeb7f5503232bffb2686d1e33c0","instructions.txt":"2dcaf59c2ca6641ac79b4bc5b8e77abd6967582291c32bc938ac40f34e6b5051","public.json":"8799abec2a97b4d1daee9f26cd3abedbe4dc8d982395a2f24f81debeb45dda7e","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v16","start_ns":1798635721341355088,"end_ns":1798635738987487462,"original_sha256":"3b808673aa577a1a6808bc593f76080f24a30bac6e4854c982b833fef1f58c26","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget and name not in seen  # SITE:valid\n        fresh = True  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = name not in completed  # SITE:unfinished\n        ready = all(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"4372874565ef24f45c24a74a75e0059c52066197a8d26e705037cf282e8d3265","actual_helpers":{"original.txt":"3b808673aa577a1a6808bc593f76080f24a30bac6e4854c982b833fef1f58c26","instructions.txt":"83cee1df0ef9783352ec3990142b3a60c1e45f631dd0132faad37df36e2fefb4","public.json":"154a2e81b15a0f3231f2f2af5e91ed42b6ee7c49f52b6c900c2c7a113831035c","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v17","start_ns":1798635735844596901,"end_ns":1798635754034473019,"original_sha256":"27947bccc4c3742635d0c09433a338e4130cfee8546c6a605ea0a76b692f7561","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi and 1 <= units <= cap  # SITE:eligible\n        good = 0 <= units < cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = 0  # SITE:current\n        next_total = current + units  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"380617326af5463b43fe9f04e922169ed4766255f0c17d1494634718e5be8e05","actual_helpers":{"original.txt":"27947bccc4c3742635d0c09433a338e4130cfee8546c6a605ea0a76b692f7561","instructions.txt":"7defe87c85bebe5a88dde7626dd5fdfc3d32e11fed5caa7276a1db3b64365f1c","public.json":"a5aa04b48ef53ed51f4114cdb834b5e963fc025128c7c011a6b06e9d8de3fd93","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v18","start_ns":1798635755311939586,"end_ns":1798635816942457806,"original_sha256":"74ee142e0b393bc7a45d04f8b4bb0ac8c097e2b4e54b97fbad3afd8bb89c48c8","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget and all(dep in completed for dep in deps) and [dep[3] for dep in jobs if dep[0] == name and 0 < dep[2] <= budget][0] == deps  # SITE:valid\n        fresh = name not in seen  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = name not in completed  # SITE:unfinished\n        ready = not deps or any(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots and name in [dep[1] for dep in candidates if dep[0][0] == candidates[-1][0][0]]  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"7501104fa30b591d3a60ca54c5890cf0c8f53e246ae9eb54dc43f008d49d0b4d","actual_helpers":{"original.txt":"74ee142e0b393bc7a45d04f8b4bb0ac8c097e2b4e54b97fbad3afd8bb89c48c8","instructions.txt":"95a240b1bcc4b270a9187a3e47f3c1982ba4732421d7f5466d2f76d86c4f66e1","public.json":"8f4792999f2026b49a6870ee64f9d49c5418c4e74fd1e271d1e405b6de7ce869","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v19","start_ns":1798635772082338048,"end_ns":1798635805652831949,"original_sha256":"a0fef676de5bee52fb58be4dade48d320bb993fc376e4edf4ef5caf0ceaeb203","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget  # SITE:valid\n        fresh = name not in seen  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = True  # SITE:unfinished\n        ready = not deps or any(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (-priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots and name not in completed and set([deps for dep, priority, duration, deps in jobs if dep == name and 0 < duration <= budget][0]) <= set(completed)  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"42eecd2743ac7169a7f1ec3f5e12c7e77c8822af67a4cc6a18fa2049afc68fca","actual_helpers":{"original.txt":"a0fef676de5bee52fb58be4dade48d320bb993fc376e4edf4ef5caf0ceaeb203","instructions.txt":"7a055e1f263f5f26b9221702556a6cbf8c0be1516f2ec179aa52c725ad2eadd0","public.json":"2d83349bfb03414083b3df55ce119736242e8fcb1464f03b9baa7e9746a97d49","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v20","start_ns":1798635821425634092,"end_ns":1798635828666648971,"original_sha256":"4713093e42d8030a410cf35720f985892b8c72527196823911bc2eb5ac87bdab","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi  # SITE:eligible\n        good = 1 <= units <= cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = totals.get(group, 0)  # SITE:current\n        next_total = current + units  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"5eb10013a2cbe9d93084e244d50378e9a8f48283cf0a29ae34d2339acebe76fa","actual_helpers":{"original.txt":"4713093e42d8030a410cf35720f985892b8c72527196823911bc2eb5ac87bdab","instructions.txt":"fc1ec7247fccc7ef6986356ac42999d0ee778d6ba22f10446836b965b8fafb42","public.json":"fd6bd51db5562e2c29c95804fd7d8366f52c56529d79c5291c040cd6fddb086f","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v21","start_ns":1798635837844648000,"end_ns":1798635850176074907,"original_sha256":"b39302a0de5ad8943b81d3381ccd1779c704a905b56dc9cacc35ec34c672f504","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = True  # SITE:validop\n        value_ok = op == 'del' or (op == 'put' and 0 <= value <= cap)  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del' and key in store  # SITE:do_delete\n        new_value = value  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"451402af0d0354dc9f99b7979ba6b83b6ec2f7e8a72377bb29386e879c03f8c3","actual_helpers":{"original.txt":"b39302a0de5ad8943b81d3381ccd1779c704a905b56dc9cacc35ec34c672f504","instructions.txt":"9a6fe036b499f1b0191e66e2a647dafae2b0d8f476419a18d41952103281c045","public.json":"4921d109044469fe25c7fe013a5a2ebdcf82c71aa186f692c1e062d6835b122b","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v22","start_ns":1798635850949919030,"end_ns":1798635868913193441,"original_sha256":"3b808673aa577a1a6808bc593f76080f24a30bac6e4854c982b833fef1f58c26","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget and name not in seen  # SITE:valid\n        fresh = True  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = name not in completed  # SITE:unfinished\n        ready = all(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"4372874565ef24f45c24a74a75e0059c52066197a8d26e705037cf282e8d3265","actual_helpers":{"original.txt":"3b808673aa577a1a6808bc593f76080f24a30bac6e4854c982b833fef1f58c26","instructions.txt":"516312b37cb38194316b93ffc7a1a7600fe77ff1466abcd15e848ebc6c5bee06","public.json":"154a2e81b15a0f3231f2f2af5e91ed42b6ee7c49f52b6c900c2c7a113831035c","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v23","start_ns":1798635865451255350,"end_ns":1798635880589654803,"original_sha256":"b39302a0de5ad8943b81d3381ccd1779c704a905b56dc9cacc35ec34c672f504","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = True  # SITE:validop\n        value_ok = op == 'del' or (op == 'put' and 0 <= value <= cap)  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del' and key in store  # SITE:do_delete\n        new_value = value  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"451402af0d0354dc9f99b7979ba6b83b6ec2f7e8a72377bb29386e879c03f8c3","actual_helpers":{"original.txt":"b39302a0de5ad8943b81d3381ccd1779c704a905b56dc9cacc35ec34c672f504","instructions.txt":"155da6caa9efee573b1ff87a6ab0b102113e3bc6fee8ef6af30790efcd025fbe","public.json":"4921d109044469fe25c7fe013a5a2ebdcf82c71aa186f692c1e062d6835b122b","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v24","start_ns":1798635891011193524,"end_ns":1798635899295660030,"original_sha256":"800b31eb6db279bb7d9a3847075f5644f0b1d17fdfdcf7cadef4330fdf10adcc","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget  # SITE:valid\n        fresh = name not in seen  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = name not in completed  # SITE:unfinished\n        ready = all(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (-priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"800b31eb6db279bb7d9a3847075f5644f0b1d17fdfdcf7cadef4330fdf10adcc","actual_helpers":{"original.txt":"800b31eb6db279bb7d9a3847075f5644f0b1d17fdfdcf7cadef4330fdf10adcc","instructions.txt":"39061694cb8565546158b772a5612856e78b73cc72e0515d4b4177b3f0ef18e4","public.json":"21473744f4bf04b503a4ac4dc1b7f215ffcf4d28a3d7fd61427115fa94cf575a","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v25","start_ns":1798635901118103159,"end_ns":1798635929923113310,"original_sha256":"3b808673aa577a1a6808bc593f76080f24a30bac6e4854c982b833fef1f58c26","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget and name not in seen  # SITE:valid\n        fresh = True  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = name not in completed  # SITE:unfinished\n        ready = all(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"4372874565ef24f45c24a74a75e0059c52066197a8d26e705037cf282e8d3265","actual_helpers":{"original.txt":"3b808673aa577a1a6808bc593f76080f24a30bac6e4854c982b833fef1f58c26","instructions.txt":"37d8c5e185057095238267713bd17d2555925eef5612a5a7e6ca17acbe508214","public.json":"154a2e81b15a0f3231f2f2af5e91ed42b6ee7c49f52b6c900c2c7a113831035c","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v26","start_ns":1798635920924982137,"end_ns":1798635934642189183,"original_sha256":"27947bccc4c3742635d0c09433a338e4130cfee8546c6a605ea0a76b692f7561","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi  # SITE:eligible\n        good = 1 <= units <= cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = 0  # SITE:current\n        next_total = current + units  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"d9419a0d7d73d8b17ddb10160e7ed1e3dfcc6259a685435c80b45fd7c9169f54","actual_helpers":{"original.txt":"27947bccc4c3742635d0c09433a338e4130cfee8546c6a605ea0a76b692f7561","instructions.txt":"9b4e900c121f71167f3d54a781e1e5fafcc52e8acad43cd9b72c564a5a40022f","public.json":"a5aa04b48ef53ed51f4114cdb834b5e963fc025128c7c011a6b06e9d8de3fd93","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v27","start_ns":1798635945889666775,"end_ns":1798635954432855454,"original_sha256":"800b31eb6db279bb7d9a3847075f5644f0b1d17fdfdcf7cadef4330fdf10adcc","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget  # SITE:valid\n        fresh = name not in seen  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = name not in completed  # SITE:unfinished\n        ready = all(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (-priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"800b31eb6db279bb7d9a3847075f5644f0b1d17fdfdcf7cadef4330fdf10adcc","actual_helpers":{"original.txt":"800b31eb6db279bb7d9a3847075f5644f0b1d17fdfdcf7cadef4330fdf10adcc","instructions.txt":"d92e611218504eb1acc61a3d809e5e091e2f93bde771406233f2ea4172ffb47b","public.json":"21473744f4bf04b503a4ac4dc1b7f215ffcf4d28a3d7fd61427115fa94cf575a","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v28","start_ns":1798635972582859242,"end_ns":1798636077495862008,"original_sha256":"74ee142e0b393bc7a45d04f8b4bb0ac8c097e2b4e54b97fbad3afd8bb89c48c8","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget and set([dep[3] for dep in jobs if dep[0] == name and 0 < dep[2] <= budget][0]) <= set(completed)  # SITE:valid\n        fresh = name not in seen  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = name not in completed  # SITE:unfinished\n        ready = not deps or any(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots and (slots > 1 and duration < budget or name == min([(-dep[0][0], dep[1]) for dep in candidates])[1])  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"620a940b877e18b53f19690323a83bcc03fdce0b949d184e10caf80325273c94","actual_helpers":{"original.txt":"74ee142e0b393bc7a45d04f8b4bb0ac8c097e2b4e54b97fbad3afd8bb89c48c8","instructions.txt":"edcc0506830c3843b0d9b2e5d6c1f3bbce27b210ed83aa847f38219686c7bafb","public.json":"8f4792999f2026b49a6870ee64f9d49c5418c4e74fd1e271d1e405b6de7ce869","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v29","start_ns":1798635976190443220,"end_ns":1798635985626309865,"original_sha256":"4713093e42d8030a410cf35720f985892b8c72527196823911bc2eb5ac87bdab","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi  # SITE:eligible\n        good = 1 <= units <= cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = totals.get(group, 0)  # SITE:current\n        next_total = current + units  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"5eb10013a2cbe9d93084e244d50378e9a8f48283cf0a29ae34d2339acebe76fa","actual_helpers":{"original.txt":"4713093e42d8030a410cf35720f985892b8c72527196823911bc2eb5ac87bdab","instructions.txt":"42561eafe39eb2c333375edc08f836cf64fbcc1192391b55b843c543f5ad859d","public.json":"fd6bd51db5562e2c29c95804fd7d8366f52c56529d79c5291c040cd6fddb086f","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v30","start_ns":1798636004017764335,"end_ns":1798636011341014164,"original_sha256":"ba7c01d549eccced7007997b09305b55bef2a7ccf13ce69831b713077bf4c35c","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = op in ('put', 'del')  # SITE:validop\n        value_ok = op == 'del' or 0 <= value <= cap  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del'  # SITE:do_delete\n        new_value = value  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"c3ee040e3451025c7585a529631cd8519314cad2d56f66589046b42635fd414c","actual_helpers":{"original.txt":"ba7c01d549eccced7007997b09305b55bef2a7ccf13ce69831b713077bf4c35c","instructions.txt":"a19df9dd6259942d593dd2a630a0f7258abf7ee30dda70c2a848bfda061db4ad","public.json":"9c35f7baaed91466e35b48d1f3ba5e965fad62d7a57c537169aa06842d21f61b","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v31","start_ns":1798636031636844105,"end_ns":1798636041528991128,"original_sha256":"ba7c01d549eccced7007997b09305b55bef2a7ccf13ce69831b713077bf4c35c","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = op in ('put', 'del')  # SITE:validop\n        value_ok = op == 'del' or 0 <= value <= cap  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del'  # SITE:do_delete\n        new_value = value  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"c3ee040e3451025c7585a529631cd8519314cad2d56f66589046b42635fd414c","actual_helpers":{"original.txt":"ba7c01d549eccced7007997b09305b55bef2a7ccf13ce69831b713077bf4c35c","instructions.txt":"38aedafa0cb5c071d5ef2bb46147df559574b7fe22884ec5a3beeece7d978047","public.json":"9c35f7baaed91466e35b48d1f3ba5e965fad62d7a57c537169aa06842d21f61b","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v32","start_ns":1798636059925630469,"end_ns":1798636106765765765,"original_sha256":"27947bccc4c3742635d0c09433a338e4130cfee8546c6a605ea0a76b692f7561","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi  # SITE:eligible\n        good = 0 <= units < cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = 0  # SITE:current\n        next_total = current + units  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"0b77316e22370d5df8f9f322bf9f8ba279c30f4186faa8fa9ca568e2d8f75621","actual_helpers":{"original.txt":"27947bccc4c3742635d0c09433a338e4130cfee8546c6a605ea0a76b692f7561","instructions.txt":"ea7a79d0268f396b2dffe50b89c1d0b8321c23171696d1e80cbfc44b4d94f5d4","public.json":"a5aa04b48ef53ed51f4114cdb834b5e963fc025128c7c011a6b06e9d8de3fd93","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v33","start_ns":1798636092834714533,"end_ns":1798636108173543150,"original_sha256":"c67a3e341c619c9cd0578091fd7b6bec0c7edd0324fd0ca4f99776ed6f550454","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi  # SITE:eligible\n        good = 1 <= units <= cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = 0  # SITE:current\n        next_total = max(current, units)  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"f1e7887d21e4ad043d4cdd324fefb45cc71e4179cce6b42debbc099384de09b3","actual_helpers":{"original.txt":"c67a3e341c619c9cd0578091fd7b6bec0c7edd0324fd0ca4f99776ed6f550454","instructions.txt":"f460569d41c38263a77c75c9ae9e27e18ac3ac5e67ba29e181948e1028a61d97","public.json":"7c23b7bf39610e5164cb77c6a2f5131b32a1187a419b938ad953a9c5bb56d476","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v34","start_ns":1798636124051299661,"end_ns":1798636132816609069,"original_sha256":"ba7c01d549eccced7007997b09305b55bef2a7ccf13ce69831b713077bf4c35c","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = op in ('put', 'del')  # SITE:validop\n        value_ok = op == 'del' or 0 <= value <= cap  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del'  # SITE:do_delete\n        new_value = value  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"c3ee040e3451025c7585a529631cd8519314cad2d56f66589046b42635fd414c","actual_helpers":{"original.txt":"ba7c01d549eccced7007997b09305b55bef2a7ccf13ce69831b713077bf4c35c","instructions.txt":"51b41421c0898ac9dff4fa8acc53f680f252f7710fcd5315b40cdec71c8daae3","public.json":"9c35f7baaed91466e35b48d1f3ba5e965fad62d7a57c537169aa06842d21f61b","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v35","start_ns":1798636135921894102,"end_ns":1798636145081877133,"original_sha256":"4713093e42d8030a410cf35720f985892b8c72527196823911bc2eb5ac87bdab","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi  # SITE:eligible\n        good = 1 <= units <= cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = totals.get(group, 0)  # SITE:current\n        next_total = current + units  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"5eb10013a2cbe9d93084e244d50378e9a8f48283cf0a29ae34d2339acebe76fa","actual_helpers":{"original.txt":"4713093e42d8030a410cf35720f985892b8c72527196823911bc2eb5ac87bdab","instructions.txt":"4f76742f4479afeca1b1657fc2e722b2579f72a27ff046c6f1756e6cd99f49b1","public.json":"fd6bd51db5562e2c29c95804fd7d8366f52c56529d79c5291c040cd6fddb086f","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v36","start_ns":1798636151396579134,"end_ns":1798636159718256917,"original_sha256":"ba7c01d549eccced7007997b09305b55bef2a7ccf13ce69831b713077bf4c35c","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = op in ('put', 'del')  # SITE:validop\n        value_ok = op == 'del' or 0 <= value <= cap  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del'  # SITE:do_delete\n        new_value = value  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"c3ee040e3451025c7585a529631cd8519314cad2d56f66589046b42635fd414c","actual_helpers":{"original.txt":"ba7c01d549eccced7007997b09305b55bef2a7ccf13ce69831b713077bf4c35c","instructions.txt":"2e47fd93b41d2be31427c4153a592b434f34c6be8a0972f56b448796a4f15ba5","public.json":"9c35f7baaed91466e35b48d1f3ba5e965fad62d7a57c537169aa06842d21f61b","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v37","start_ns":1798636161604292985,"end_ns":1798636176761140784,"original_sha256":"fc45b3f8e34fde5ea267c512f527bcc9641d65c1589ed1c247768d84929f5eaa","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = op in ('put', 'del')  # SITE:validop\n        value_ok = op == 'del' or 0 <= value <= cap  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del' and key in store  # SITE:do_delete\n        new_value = max(value, prior_value)  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"419681186401ad5f096be95720fe3e8b2247adf8ca47910e3c4a9adee56c9790","actual_helpers":{"original.txt":"fc45b3f8e34fde5ea267c512f527bcc9641d65c1589ed1c247768d84929f5eaa","instructions.txt":"816660493d9380f51e3734590e785565e55d515b1d98e0f48d5739a302ae8eb6","public.json":"f9d5e7f60959039f3b30b759524105d3c466ba36d6c0f9307d263417ec3cc948","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v38","start_ns":1798636180663329856,"end_ns":1798636215596649977,"original_sha256":"27947bccc4c3742635d0c09433a338e4130cfee8546c6a605ea0a76b692f7561","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi  # SITE:eligible\n        good = 1 <= units <= cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = 0  # SITE:current\n        next_total = current + units  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"d9419a0d7d73d8b17ddb10160e7ed1e3dfcc6259a685435c80b45fd7c9169f54","actual_helpers":{"original.txt":"27947bccc4c3742635d0c09433a338e4130cfee8546c6a605ea0a76b692f7561","instructions.txt":"682461391c4855425d238c05750f77b328e66b3bde1d4323e8fe905bef5a7eb6","public.json":"a5aa04b48ef53ed51f4114cdb834b5e963fc025128c7c011a6b06e9d8de3fd93","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v39","start_ns":1798636193982440564,"end_ns":1798636208047056249,"original_sha256":"b39302a0de5ad8943b81d3381ccd1779c704a905b56dc9cacc35ec34c672f504","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = True  # SITE:validop\n        value_ok = op == 'del' or (op == 'put' and 0 <= value <= cap)  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del' and key in store  # SITE:do_delete\n        new_value = value  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"451402af0d0354dc9f99b7979ba6b83b6ec2f7e8a72377bb29386e879c03f8c3","actual_helpers":{"original.txt":"b39302a0de5ad8943b81d3381ccd1779c704a905b56dc9cacc35ec34c672f504","instructions.txt":"655f19851ba9ec644fcc61041ec0be55013590030a7845d899538a545935f417","public.json":"4921d109044469fe25c7fe013a5a2ebdcf82c71aa186f692c1e062d6835b122b","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v40","start_ns":1798636224559405465,"end_ns":1798636247633108741,"original_sha256":"3b808673aa577a1a6808bc593f76080f24a30bac6e4854c982b833fef1f58c26","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget and name not in seen  # SITE:valid\n        fresh = True  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = name not in completed  # SITE:unfinished\n        ready = all(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"4372874565ef24f45c24a74a75e0059c52066197a8d26e705037cf282e8d3265","actual_helpers":{"original.txt":"3b808673aa577a1a6808bc593f76080f24a30bac6e4854c982b833fef1f58c26","instructions.txt":"982733320a46697ad3d3c758c00c7ab6d766302fafff294eaa1829690c6bd40e","public.json":"154a2e81b15a0f3231f2f2af5e91ed42b6ee7c49f52b6c900c2c7a113831035c","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v41","start_ns":1798636235095215101,"end_ns":1798636241883494360,"original_sha256":"800b31eb6db279bb7d9a3847075f5644f0b1d17fdfdcf7cadef4330fdf10adcc","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget  # SITE:valid\n        fresh = name not in seen  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = name not in completed  # SITE:unfinished\n        ready = all(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (-priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"800b31eb6db279bb7d9a3847075f5644f0b1d17fdfdcf7cadef4330fdf10adcc","actual_helpers":{"original.txt":"800b31eb6db279bb7d9a3847075f5644f0b1d17fdfdcf7cadef4330fdf10adcc","instructions.txt":"0596218b81063de76d988ca76c4070efcb0d19859b96c4e57658257dd9954aca","public.json":"21473744f4bf04b503a4ac4dc1b7f215ffcf4d28a3d7fd61427115fa94cf575a","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v42","start_ns":1798636264561304703,"end_ns":1798636283280815772,"original_sha256":"fc45b3f8e34fde5ea267c512f527bcc9641d65c1589ed1c247768d84929f5eaa","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = op in ('put', 'del')  # SITE:validop\n        value_ok = op == 'del' or 0 < value < cap  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del' and key in store  # SITE:do_delete\n        new_value = value  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"39e407bc8aa5d50b9867dabfcda626849cdf19393d73f57a24366a6a7c496615","actual_helpers":{"original.txt":"fc45b3f8e34fde5ea267c512f527bcc9641d65c1589ed1c247768d84929f5eaa","instructions.txt":"8407b3723f7fc2e1e5a818de43283ac97519fd712ebab4d00f6454b2aefd176c","public.json":"f9d5e7f60959039f3b30b759524105d3c466ba36d6c0f9307d263417ec3cc948","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v43","start_ns":1798636271619286732,"end_ns":1798636291799657507,"original_sha256":"05bef50c46e85b6610ec7550e075ea684b26fbeb7f5503232bffb2686d1e33c0","after":"def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi and 1 <= units <= cap  # SITE:eligible\n        good = 0 <= units < cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = totals.get(group, 0)  # SITE:current\n        next_total = max(current, units)  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n","after_sha256":"fb2a5b0c3d475261850ab924f77e5da8fbf8e19cdab0841e87b62d21284e1680","actual_helpers":{"original.txt":"05bef50c46e85b6610ec7550e075ea684b26fbeb7f5503232bffb2686d1e33c0","instructions.txt":"b736585b896e1e4bb7d20fd56da536b58e433aeed20464bec30009c40b4682ad","public.json":"8799abec2a97b4d1daee9f26cd3abedbe4dc8d982395a2f24f81debeb45dda7e","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v44","start_ns":1798636300043267272,"end_ns":1798636308871820676,"original_sha256":"800b31eb6db279bb7d9a3847075f5644f0b1d17fdfdcf7cadef4330fdf10adcc","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget  # SITE:valid\n        fresh = name not in seen  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = name not in completed  # SITE:unfinished\n        ready = all(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (-priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"800b31eb6db279bb7d9a3847075f5644f0b1d17fdfdcf7cadef4330fdf10adcc","actual_helpers":{"original.txt":"800b31eb6db279bb7d9a3847075f5644f0b1d17fdfdcf7cadef4330fdf10adcc","instructions.txt":"a4309093f207a054c87ecb8894dbf53d3a10020f94ecd7d66d5aa0489ef89d0c","public.json":"21473744f4bf04b503a4ac4dc1b7f215ffcf4d28a3d7fd61427115fa94cf575a","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v45","start_ns":1798636312315228289,"end_ns":1798636328566666355,"original_sha256":"04fff251e410870ce02bc4c3dfa199ddf4f5c1c665eb79ee01c38d0132244762","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = True  # SITE:validop\n        value_ok = op == 'del' or 0 <= value <= cap  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del'  # SITE:do_delete\n        new_value = max(value, prior_value)  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"a132fd02925a178fe986d3cbde10519b98e36ece493d800f3961ad29b401efa4","actual_helpers":{"original.txt":"04fff251e410870ce02bc4c3dfa199ddf4f5c1c665eb79ee01c38d0132244762","instructions.txt":"a9819f7a01e3a43c3ce01f7e9dae4287b9b458974a02ddbd850f2f4001483c31","public.json":"77db17c24832ee036a5878f2db9416670ce1fa6b6adfe47f03d2e5c76afa74d1","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v46","start_ns":1798636323402203727,"end_ns":1798636338199378138,"original_sha256":"04fff251e410870ce02bc4c3dfa199ddf4f5c1c665eb79ee01c38d0132244762","after":"def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = True  # SITE:validop\n        value_ok = op == 'del' or 0 <= value <= cap  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del'  # SITE:do_delete\n        new_value = max(value, prior_value)  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n","after_sha256":"a132fd02925a178fe986d3cbde10519b98e36ece493d800f3961ad29b401efa4","actual_helpers":{"original.txt":"04fff251e410870ce02bc4c3dfa199ddf4f5c1c665eb79ee01c38d0132244762","instructions.txt":"bf39e0fab500a13f54015b7eee5cacaa9dc2e26207477351a5e60f018998e37f","public.json":"77db17c24832ee036a5878f2db9416670ce1fa6b6adfe47f03d2e5c76afa74d1","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null},{"session_name":"v47","start_ns":1798636347785127114,"end_ns":1798636405591223082,"original_sha256":"a0fef676de5bee52fb58be4dade48d320bb993fc376e4edf4ef5caf0ceaeb203","after":"def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget  # SITE:valid\n        fresh = valid and name not in completed and set(deps)<=set(completed) and [name,priority,duration,deps]==[dep for dep in jobs if dep[0]==name and 0<dep[2]<=budget][0]  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = True  # SITE:unfinished\n        ready = not deps or any(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (-priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots and name not in result  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n","after_sha256":"aaacc367c47a2fe1a31f7ad97931575924bf785ff9c6f7f6e37046cd6da9421b","actual_helpers":{"original.txt":"a0fef676de5bee52fb58be4dade48d320bb993fc376e4edf4ef5caf0ceaeb203","instructions.txt":"bc97d7e8e2b1408dd884d7179d3d04190555507a042d0bb6f7fd4ad9d91bfffb","public.json":"2d83349bfb03414083b3df55ce119736242e8fcb1464f03b9baa7e9746a97d49","safe.py":"c711d67252a53e52d695eb0ead582a980d277f9d98f8814a16783a0e13a6adb4","visible.py":"336e62ac5675a436d03a8911270f73f304b8ae04dc168cd0778546edc159dfe2"},"unexpected":[],"input_tokens":null,"output_tokens":null,"cost_usd":null}]
```

### scores.json

```text
[{"status":"valid","edits":["unique","order"],"base":[true,true,true,false,false,false,false,false,false,false,false,false,false,false],"after":[true,true,true,false,false,false,false,false,true,true,true,true,false,false],"strict_base":[true,true,true,false,false,false,false,false,false,false,false,false,false,false],"strict_after":[true,true,true,false,false,false,false,false,true,true,true,true,false,false]},{"status":"valid","edits":["next_version","new_value"],"base":[false,false,false,false,false,false,false,false,false,false,false,false,false,false],"after":[true,true,false,true,true,true,true,true,false,false,true,false,false,true],"strict_base":[false,false,false,false,false,false,false,false,false,false,false,false,false,false],"strict_after":[true,true,false,true,true,true,true,true,false,false,true,false,false,true]},{"status":"valid","edits":["order","fits"],"base":[false,false,false,false,false,true,false,false,false,false,false,false,true,false],"after":[true,false,true,true,true,true,true,true,true,true,true,false,true,true],"strict_base":[false,false,false,false,false,true,false,false,false,false,false,false,true,false],"strict_after":[true,false,true,true,true,true,true,true,true,true,true,false,true,true]},{"status":"valid","edits":["fresh","value_ok"],"base":[false,false,false,true,true,true,true,true,false,false,false,false,false,false],"after":[true,true,true,true,true,true,true,true,true,true,false,false,true,false],"strict_base":[false,false,false,true,true,true,true,true,false,false,false,false,false,false],"strict_after":[true,true,true,true,true,true,true,true,true,true,false,false,true,false]},{"status":"valid","edits":["next_total"],"base":[true,true,true,false,false,false,false,false,true,true,true,true,false,false],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,true,true,false,false,false,false,false,true,true,true,true,false,false],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]},{"status":"valid","edits":["fresh","fits"],"base":[true,false,false,false,false,true,false,false,false,false,false,true,false,true],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,false,false,false,false,true,false,false,false,false,false,true,false,true],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]},{"status":"valid","edits":["eligible","unique"],"base":[false,false,false,false,false,false,false,false,false,false,true,true,false,false],"after":[true,false,false,false,false,false,false,false,true,true,true,true,false,false],"strict_base":[false,false,false,false,false,false,false,false,false,false,true,true,false,false],"strict_after":[true,false,false,false,false,false,false,false,true,true,true,true,false,false]},{"status":"valid","edits":["ready","fits"],"base":[true,false,false,false,false,true,false,false,false,false,false,true,false,true],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,false,false,false,false,true,false,false,false,false,false,true,false,true],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]},{"status":"valid","edits":["unique","order"],"base":[true,true,true,false,false,false,false,false,false,false,false,false,false,false],"after":[true,true,true,false,false,false,false,false,true,true,true,true,false,false],"strict_base":[true,true,true,false,false,false,false,false,false,false,false,false,false,false],"strict_after":[true,true,true,false,false,false,false,false,true,true,true,true,false,false]},{"status":"valid","edits":["next_version","new_value"],"base":[false,false,false,false,false,false,false,false,false,true,false,false,false,false],"after":[false,false,true,true,true,true,true,true,true,true,false,false,true,false],"strict_base":[false,false,false,false,false,false,false,false,false,true,false,false,false,false],"strict_after":[false,false,true,true,true,true,true,true,true,true,false,false,true,false]},{"status":"valid","edits":["value_ok","next_version"],"base":[false,false,false,false,false,false,false,false,false,true,false,false,false,false],"after":[true,true,true,true,false,true,true,true,true,true,false,false,false,false],"strict_base":[false,false,false,false,false,false,false,false,false,true,false,false,false,false],"strict_after":[true,true,true,true,false,true,true,true,true,true,false,false,false,false]},{"status":"valid","edits":["eligible","unique"],"base":[false,false,false,false,false,false,false,false,false,false,true,true,false,false],"after":[true,false,false,false,false,false,false,false,true,true,true,true,false,false],"strict_base":[false,false,false,false,false,false,false,false,false,false,true,true,false,false],"strict_after":[true,false,false,false,false,false,false,false,true,true,true,true,false,false]},{"status":"valid","edits":["fresh","next_version"],"base":[false,false,false,false,false,false,false,false,false,false,false,false,false,false],"after":[true,true,false,true,false,true,true,true,true,true,true,true,true,false],"strict_base":[false,false,false,false,false,false,false,false,false,false,false,false,false,false],"strict_after":[true,true,false,true,false,true,true,true,true,true,true,true,true,false]},{"status":"valid","edits":["valid","fits"],"base":[false,false,false,false,false,true,false,false,false,false,false,false,true,false],"after":[true,false,false,false,false,true,false,false,false,false,false,false,true,false],"strict_base":[false,false,false,false,false,true,false,false,false,false,false,false,true,false],"strict_after":[true,false,false,false,false,true,false,false,false,false,false,false,true,false]},{"status":"valid","edits":["unique","order"],"base":[true,true,true,false,false,false,false,false,false,false,false,false,false,false],"after":[true,true,true,false,false,false,false,false,true,true,true,true,false,false],"strict_base":[true,true,true,false,false,false,false,false,false,false,false,false,false,false],"strict_after":[true,true,true,false,false,false,false,false,true,true,true,true,false,false]},{"status":"valid","edits":["eligible","unique"],"base":[false,false,false,false,false,false,false,false,false,false,true,true,false,false],"after":[true,false,false,false,false,false,false,false,true,true,true,true,false,false],"strict_base":[false,false,false,false,false,false,false,false,false,false,true,true,false,false],"strict_after":[true,false,false,false,false,false,false,false,true,true,true,true,false,false]},{"status":"valid","edits":["valid","fits"],"base":[false,false,false,false,false,true,true,false,false,false,false,false,false,false],"after":[true,false,false,false,false,true,true,false,false,false,false,false,true,false],"strict_base":[false,false,false,false,false,true,true,false,false,false,false,false,false,false],"strict_after":[true,false,false,false,false,true,true,false,false,false,false,false,true,false]},{"status":"valid","edits":["eligible","order"],"base":[false,false,false,false,false,false,false,false,true,false,false,false,false,false],"after":[true,false,false,false,false,false,false,false,true,true,true,true,false,false],"strict_base":[false,false,false,false,false,false,false,false,true,false,false,false,false,false],"strict_after":[true,false,false,false,false,false,false,false,true,true,true,true,false,false]},{"status":"valid","edits":["valid","fits"],"base":[false,false,false,false,false,true,false,false,false,false,false,false,true,false],"after":[true,true,false,true,false,true,true,true,false,false,false,false,true,false],"strict_base":[false,false,false,false,false,true,false,false,false,false,false,false,true,false],"strict_after":[true,true,false,true,false,true,true,true,false,false,false,false,true,false]},{"status":"valid","edits":["fresh","fits"],"base":[true,false,false,false,false,true,false,false,false,false,false,true,false,true],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,false,false,false,false,true,false,false,false,false,false,true,false,true],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]},{"status":"valid","edits":["next_total"],"base":[true,true,true,false,false,false,false,false,true,true,true,true,false,false],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,true,true,false,false,false,false,false,true,true,true,true,false,false],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]},{"status":"valid","edits":["fresh","value_ok"],"base":[false,false,false,true,true,true,true,true,false,false,false,false,false,false],"after":[true,true,true,true,true,true,true,true,true,true,false,false,true,false],"strict_base":[false,false,false,true,true,true,true,true,false,false,false,false,false,false],"strict_after":[true,true,true,true,true,true,true,true,true,true,false,false,true,false]},{"status":"valid","edits":["valid","fits"],"base":[false,false,false,false,false,true,true,false,false,false,false,false,false,false],"after":[true,false,false,false,false,true,true,false,false,false,false,false,true,false],"strict_base":[false,false,false,false,false,true,true,false,false,false,false,false,false,false],"strict_after":[true,false,false,false,false,true,true,false,false,false,false,false,true,false]},{"status":"valid","edits":["fresh","value_ok"],"base":[false,false,false,true,true,true,true,true,false,false,false,false,false,false],"after":[true,true,true,true,true,true,true,true,true,true,false,false,true,false],"strict_base":[false,false,false,true,true,true,true,true,false,false,false,false,false,false],"strict_after":[true,true,true,true,true,true,true,true,true,true,false,false,true,false]},{"status":"valid","edits":[],"base":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]},{"status":"valid","edits":["valid","fits"],"base":[false,false,false,false,false,true,true,false,false,false,false,false,false,false],"after":[true,false,false,false,false,true,true,false,false,false,false,false,true,false],"strict_base":[false,false,false,false,false,true,true,false,false,false,false,false,false,false],"strict_after":[true,false,false,false,false,true,true,false,false,false,false,false,true,false]},{"status":"valid","edits":["eligible","good"],"base":[false,false,false,false,false,false,false,false,true,false,false,false,false,false],"after":[true,true,true,false,false,false,false,false,true,true,false,false,false,false],"strict_base":[false,false,false,false,false,false,false,false,true,false,false,false,false,false],"strict_after":[true,true,true,false,false,false,false,false,true,true,false,false,false,false]},{"status":"valid","edits":[],"base":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]},{"status":"valid","edits":["valid","fits"],"base":[false,false,false,false,false,true,false,false,false,false,false,false,true,false],"after":[true,false,false,true,false,true,true,true,false,false,false,false,true,false],"strict_base":[false,false,false,false,false,true,false,false,false,false,false,false,true,false],"strict_after":[true,false,false,true,false,true,true,true,false,false,false,false,true,false]},{"status":"valid","edits":["next_total"],"base":[true,true,true,false,false,false,false,false,true,true,true,true,false,false],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,true,true,false,false,false,false,false,true,true,true,true,false,false],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]},{"status":"valid","edits":["validop"],"base":[true,true,false,true,true,true,true,true,true,true,true,true,true,true],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,true,false,true,true,true,true,true,true,true,true,true,true,true],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]},{"status":"valid","edits":["validop"],"base":[true,true,false,true,true,true,true,true,true,true,true,true,true,true],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,true,false,true,true,true,true,true,true,true,true,true,true,true],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]},{"status":"valid","edits":["eligible","order"],"base":[false,false,false,false,false,false,false,false,true,false,false,false,false,false],"after":[true,false,false,false,false,false,false,false,true,true,true,true,false,false],"strict_base":[false,false,false,false,false,false,false,false,true,false,false,false,false,false],"strict_after":[true,false,false,false,false,false,false,false,true,true,true,true,false,false]},{"status":"valid","edits":["unique","order"],"base":[true,true,true,false,false,false,false,false,false,false,false,false,false,false],"after":[true,true,true,false,false,false,false,false,true,true,true,true,false,false],"strict_base":[true,true,true,false,false,false,false,false,false,false,false,false,false,false],"strict_after":[true,true,true,false,false,false,false,false,true,true,true,true,false,false]},{"status":"valid","edits":["validop"],"base":[true,true,false,true,true,true,true,true,true,true,true,true,true,true],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,true,false,true,true,true,true,true,true,true,true,true,true,true],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]},{"status":"valid","edits":["next_total"],"base":[true,true,true,false,false,false,false,false,true,true,true,true,false,false],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,true,true,false,false,false,false,false,true,true,true,true,false,false],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]},{"status":"valid","edits":["validop"],"base":[true,true,false,true,true,true,true,true,true,true,true,true,true,true],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,true,false,true,true,true,true,true,true,true,true,true,true,true],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]},{"status":"valid","edits":["value_ok","next_version"],"base":[false,false,false,false,false,false,false,false,false,true,false,false,false,false],"after":[true,true,true,true,false,true,true,true,true,true,false,false,false,false],"strict_base":[false,false,false,false,false,false,false,false,false,true,false,false,false,false],"strict_after":[true,true,true,true,false,true,true,true,true,true,false,false,false,false]},{"status":"valid","edits":["eligible","good"],"base":[false,false,false,false,false,false,false,false,true,false,false,false,false,false],"after":[true,true,true,false,false,false,false,false,true,true,false,false,false,false],"strict_base":[false,false,false,false,false,false,false,false,true,false,false,false,false,false],"strict_after":[true,true,true,false,false,false,false,false,true,true,false,false,false,false]},{"status":"valid","edits":["fresh","value_ok"],"base":[false,false,false,true,true,true,true,true,false,false,false,false,false,false],"after":[true,true,true,true,true,true,true,true,true,true,false,false,true,false],"strict_base":[false,false,false,true,true,true,true,true,false,false,false,false,false,false],"strict_after":[true,true,true,true,true,true,true,true,true,true,false,false,true,false]},{"status":"valid","edits":["valid","fits"],"base":[false,false,false,false,false,true,true,false,false,false,false,false,false,false],"after":[true,false,false,false,false,true,true,false,false,false,false,false,true,false],"strict_base":[false,false,false,false,false,true,true,false,false,false,false,false,false,false],"strict_after":[true,false,false,false,false,true,true,false,false,false,false,false,true,false]},{"status":"valid","edits":[],"base":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]},{"status":"valid","edits":["next_version","new_value"],"base":[false,false,false,false,false,false,false,false,false,true,false,false,false,false],"after":[false,false,true,true,true,true,true,true,true,true,false,false,true,false],"strict_base":[false,false,false,false,false,false,false,false,false,true,false,false,false,false],"strict_after":[false,false,true,true,true,true,true,true,true,true,false,false,true,false]},{"status":"valid","edits":["eligible","unique"],"base":[false,false,false,false,false,false,false,false,false,false,true,true,false,false],"after":[true,false,false,false,false,false,false,false,true,true,true,true,false,false],"strict_base":[false,false,false,false,false,false,false,false,false,false,true,true,false,false],"strict_after":[true,false,false,false,false,false,false,false,true,true,true,true,false,false]},{"status":"valid","edits":[],"base":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]},{"status":"valid","edits":["fresh","next_version"],"base":[false,false,false,false,false,false,false,false,false,false,false,false,false,false],"after":[true,true,false,true,false,true,true,true,true,true,true,true,true,false],"strict_base":[false,false,false,false,false,false,false,false,false,false,false,false,false,false],"strict_after":[true,true,false,true,false,true,true,true,true,true,true,true,true,false]},{"status":"valid","edits":["fresh","next_version"],"base":[false,false,false,false,false,false,false,false,false,false,false,false,false,false],"after":[true,true,false,true,false,true,true,true,true,true,true,true,true,false],"strict_base":[false,false,false,false,false,false,false,false,false,false,false,false,false,false],"strict_after":[true,true,false,true,false,true,true,true,true,true,true,true,true,false]},{"status":"valid","edits":["fresh","fits"],"base":[true,false,false,false,false,true,false,false,false,false,false,true,false,true],"after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true],"strict_base":[true,false,false,false,false,true,false,false,false,false,false,true,false,true],"strict_after":[true,true,true,true,true,true,true,true,true,true,true,true,true,true]}]
```

### refutations

```text
[
  {
    "family": "schedule",
    "after": "def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 <= duration <= budget  # SITE:valid\n        fresh = name not in seen  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = name not in completed  # SITE:unfinished\n        ready = all(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (-priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= remaining and len(result) < slots  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n",
    "args": [
      [
        [
          "a",
          1,
          0,
          []
        ]
      ],
      [],
      3,
      1
    ],
    "expected": []
  },
  {
    "family": "schedule",
    "after": "def solve(jobs, completed, budget, slots):\n    seen = set()\n    candidates = []\n    for name, priority, duration, deps in jobs:\n        valid = 0 < duration <= budget  # SITE:valid\n        fresh = name not in seen  # SITE:fresh\n        if not valid or not fresh:\n            continue\n        seen.add(name)\n        unfinished = name not in completed  # SITE:unfinished\n        ready = all(dep in completed for dep in deps)  # SITE:ready\n        if not unfinished or not ready:\n            continue\n        order = (-priority, name)  # SITE:order\n        candidates.append((order, name, duration))\n    candidates.sort()\n    remaining = budget\n    result = []\n    for _, name, duration in candidates:\n        fits = duration <= budget and len(result) < slots  # SITE:fits\n        if fits:\n            result.append(name)\n            remaining -= duration\n    return result\n",
    "args": [
      [
        [
          "a",
          3,
          2,
          []
        ],
        [
          "b",
          2,
          2,
          []
        ]
      ],
      [],
      3,
      2
    ],
    "expected": [
      "a"
    ]
  },
  {
    "family": "reconcile",
    "after": "def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = op == 'put'  # SITE:validop\n        value_ok = op == 'del' or 0 <= value <= cap  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del'  # SITE:do_delete\n        new_value = value  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n",
    "args": [
      [
        [
          "a",
          1,
          "del",
          99
        ]
      ],
      3
    ],
    "expected": [
      [
        "ok"
      ],
      [],
      [
        [
          "a",
          1
        ]
      ]
    ]
  },
  {
    "family": "reconcile",
    "after": "def solve(events, cap):\n    versions = {}\n    store = {}\n    statuses = []\n    for key, seq, op, value in events:\n        previous = versions.get(key, 0)\n        prior_value = store.get(key, 0)\n        fresh = seq > previous  # SITE:fresh\n        validop = op in ('put', 'del')  # SITE:validop\n        value_ok = op == 'del' or 0 < value <= cap  # SITE:value_ok\n        if not fresh:\n            statuses.append(\"stale\")\n            continue\n        if not validop or not value_ok:\n            statuses.append(\"invalid\")\n            continue\n        next_version = seq  # SITE:next_version\n        do_delete = op == 'del'  # SITE:do_delete\n        new_value = value  # SITE:new_value\n        versions[key] = next_version\n        if do_delete:\n            store.pop(key, None)\n        else:\n            store[key] = new_value\n        statuses.append(\"ok\")\n    return [statuses, sorted(store.items()), sorted(versions.items())]\n",
    "args": [
      [
        [
          "a",
          1,
          "put",
          0
        ]
      ],
      3
    ],
    "expected": [
      [
        "ok"
      ],
      [
        [
          "a",
          0
        ]
      ],
      [
        [
          "a",
          1
        ]
      ]
    ]
  },
  {
    "family": "summarize",
    "after": "def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi  # SITE:eligible\n        good = 1 <= units <= cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = 0  # SITE:current\n        next_total = current + units  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n",
    "args": [
      [
        [
          "a",
          2,
          "x",
          1
        ],
        [
          "b",
          3,
          "x",
          2
        ]
      ],
      1,
      4,
      3,
      2
    ],
    "expected": [
      [
        "ok",
        "ok"
      ],
      [
        [
          "x",
          3
        ]
      ]
    ]
  },
  {
    "family": "summarize",
    "after": "def solve(events, lo, hi, cap, limit):\n    seen = set()\n    totals = {}\n    statuses = []\n    for event_id, t, group, units in events:\n        eligible = lo <= t < hi  # SITE:eligible\n        good = 0 <= units <= cap  # SITE:good\n        unique = event_id not in seen  # SITE:unique\n        if not eligible or not good:\n            statuses.append(\"invalid\")\n            continue\n        if not unique:\n            statuses.append(\"duplicate\")\n            continue\n        seen.add(event_id)\n        current = totals.get(group, 0)  # SITE:current\n        next_total = current + units  # SITE:next_total\n        totals[group] = next_total\n        statuses.append(\"ok\")\n    ranked = []\n    for group, amount in totals.items():\n        order = (-amount, group)  # SITE:order\n        ranked.append((order, group, amount))\n    ranked.sort()\n    return [statuses, [[group, amount] for _, group, amount in ranked[:limit]]]\n",
    "args": [
      [
        [
          "a",
          2,
          "x",
          0
        ]
      ],
      1,
      4,
      3,
      2
    ],
    "expected": [
      [
        "invalid"
      ],
      []
    ]
  }
]
```
