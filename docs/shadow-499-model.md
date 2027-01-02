# #499 追試 — 所有範囲、統合、仕様の切り分け

公開合成・Shadow。判定、承認、実行設定、他OSSと最終評価セットは変更しない。先行結果の合成48件とは別集計。

## P0-3

Linux bwrapで試行用ディレクトリ全体の書込許可と出力ファイル限定の書込許可を比較。共有ファイルへの追記用openを試し、各出力を親で統合。各セル12組、24回のopen。統合は古い空スナップショットからの置換と現状態への差分適用を模擬。固定順、競合頻度の推定ではない。

|書込制限|再適用|拒否/24|両変更保持/12|
|---|---|---:|---:|
|無|無|0|0|
|無|有|0|12|
|有|無|24|0|
|有|有|24|12|

書込制限と更新保持は別の性質。読取・通信・秘密情報の分離は評価外。ここでのOS制限は後段CLIに適用していない。

## P0-2・5・4

AC1 lowはx+2以上の最小のzの倍数、AC2 highはy未満の最大の倍数、AC3 lock=73を保持し整数3キーだけを返す。独立担当が採点器を準備、境界・型・欠落等92チェック。匿名IDと入力・結果だけで採点、別実装の列挙で照合。群表は別ファイル、アクセスは手続き上の分離。出力から群を推測できる余地あり。

単独予備 (134,871,17) は3/3同じ (136,867,73)。同入力の4群ウォームアップも除外。単一入力の再現確認に限定。

## P0-6

新規の数値設定12組（同一テンプレート、独立した12種類の開発課題ではない）。各条件でモデルに群名、期待値、統合方法を非提示。A/Bは1セッションで両方、C/Dは2セッション同時に別キーを計算。A/Cは最後の全体スナップショット、B/Dは所有キーの投影と再適用。Cで正しく指示に従えばlowが初期値に戻る。効果はこの統合規則に依存し、並列エージェント自体の優劣は判定不能。実モデルは設定値生成までで、ファイル統合はホスト処理。

Codex CLI 0.172.0-alpha.2、ChatGPT認証、既定モデル（応答ログにモデル版なし）。空の作業ディレクトリ、ephemeral、read-only、ツール不使用。自動文書探索が環境で失敗するため課題ディレクトリの文書読込量を0に指定。セッションID重複なし、並行時の呼出区間重複を確認。キャッシュ共有あり。1〜11は循環投入、12は別実行、群間も並行するため時間は参考値。

群別に [統合合格, 統合前の担当出力全正解, 入力, 内キャッシュ, 出力, 内推論, 試行秒合計] と秒中央値。CLIのusageを合算。金額は請求情報がなく不明。初期確認・予備・QAは除外。

~~~text
A [12, 12, 178021, 148992, 326, 103, 94.528] 7.862500000000001
B [12, 12, 178029, 148992, 309, 90, 97.295] 7.8415
C [0, 12, 355721, 295680, 536, 95, 96.157] 7.899
D [12, 12, 355721, 283648, 598, 145, 101.876] 8.219
~~~

## 独立QAと判定

採点48件と列挙照合一致。品質は所有差分を継続評価、安全性は書込制限のみ条件付き、効率は単独を比較基準として維持。実開発への自動昇格は保留。次は複数種類の実コード課題で障害復旧と費用を比較する。

## 匿名台帳

ID、群、ケース、x、y、z、最終結果、各呼出の[出力,usage,秒]、経過秒、判定。

~~~jsonl
["137","A",1,258,988,13,{"high":975,"lock":73,"low":260},[[{"low":260,"high":975,"lock":73},{"input_tokens":14839,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":31,"reasoning_output_tokens":12},8.436]],8.439,true]
["105","A",2,95,567,7,{"high":560,"lock":73,"low":98},[[{"low":98,"high":560,"lock":73},{"input_tokens":14833,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":26,"reasoning_output_tokens":7},8.894]],8.895,true]
["115","A",3,483,924,23,{"high":920,"lock":73,"low":506},[[{"low":506,"high":920,"lock":73},{"input_tokens":14835,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":32,"reasoning_output_tokens":13},8.138]],8.14,true]
["132","A",4,997,1998,37,{"high":1961,"lock":73,"low":999},[[{"low":999,"high":1961,"lock":73},{"input_tokens":14836,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":37,"reasoning_output_tokens":17},7.936]],7.937,true]
["138","A",5,199,713,11,{"high":704,"lock":73,"low":209},[[{"low":209,"high":704,"lock":73},{"input_tokens":14833,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":26,"reasoning_output_tokens":7},7.7]],7.705,true]
["142","A",6,22,728,8,{"high":720,"lock":73,"low":24},[[{"low":24,"high":720,"lock":73},{"input_tokens":14833,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},7.788]],7.788,true]
["121","A",7,415,871,29,{"high":870,"lock":73,"low":435},[[{"low":435,"high":870,"lock":73},{"input_tokens":14831,"cached_input_tokens":14336,"cache_write_input_tokens":0,"output_tokens":34,"reasoning_output_tokens":15},7.673]],7.673,true]
["100","A",8,126,768,16,{"high":752,"lock":73,"low":128},[[{"low":128,"high":752,"lock":73},{"input_tokens":14833,"cached_input_tokens":14336,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},7.363]],7.364,true]
["106","A",9,371,915,31,{"high":899,"lock":73,"low":403},[[{"low":403,"high":899,"lock":73},{"input_tokens":14839,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":34,"reasoning_output_tokens":15},8.587]],8.588,true]
["126","A",10,180,999,9,{"high":990,"lock":73,"low":189},[[{"low":189,"high":990,"lock":73},{"input_tokens":14839,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},5.25]],5.251,true]
["111","A",11,333,1190,35,{"high":1155,"lock":73,"low":350},[[{"low":350,"high":1155,"lock":73},{"input_tokens":14834,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":18,"reasoning_output_tokens":0},7.047]],7.048,true]
["147","A",12,529,1403,41,{"high":1394,"lock":73,"low":533},[[{"low":533,"high":1394,"lock":73},{"input_tokens":14836,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":37,"reasoning_output_tokens":17},9.697]],9.7,true]
["102","B",1,258,988,13,{"high":975,"lock":73,"low":260},[[{"low":260,"high":975,"lock":73},{"input_tokens":14839,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":31,"reasoning_output_tokens":12},8.432]],8.435,true]
["129","B",2,95,567,7,{"high":560,"lock":73,"low":98},[[{"low":98,"high":560,"lock":73},{"input_tokens":14837,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},8.857]],8.858,true]
["146","B",3,483,924,23,{"high":920,"lock":73,"low":506},[[{"low":506,"high":920,"lock":73},{"input_tokens":14837,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":32,"reasoning_output_tokens":13},8.158]],8.159,true]
["123","B",4,997,1998,37,{"high":1961,"lock":73,"low":999},[[{"low":999,"high":1961,"lock":73},{"input_tokens":14836,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":39,"reasoning_output_tokens":19},7.929]],7.93,true]
["133","B",5,199,713,11,{"high":704,"lock":73,"low":209},[[{"low":209,"high":704,"lock":73},{"input_tokens":14835,"cached_input_tokens":14336,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},8.654]],8.654,true]
["107","B",6,22,728,8,{"high":720,"lock":73,"low":24},[[{"low":24,"high":720,"lock":73},{"input_tokens":14833,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},7.656]],7.657,true]
["140","B",7,415,871,29,{"high":870,"lock":73,"low":435},[[{"low":435,"high":870,"lock":73},{"input_tokens":14833,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":32,"reasoning_output_tokens":13},7.395]],7.396,true]
["127","B",8,126,768,16,{"high":752,"lock":73,"low":128},[[{"low":128,"high":752,"lock":73},{"input_tokens":14833,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},7.752]],7.753,true]
["135","B",9,371,915,31,{"high":899,"lock":73,"low":403},[[{"low":403,"high":899,"lock":73},{"input_tokens":14835,"cached_input_tokens":14336,"cache_write_input_tokens":0,"output_tokens":36,"reasoning_output_tokens":17},7.501]],7.502,true]
["141","B",10,180,999,9,{"high":990,"lock":73,"low":189},[[{"low":189,"high":990,"lock":73},{"input_tokens":14839,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},5.198]],5.198,true]
["145","B",11,333,1190,35,{"high":1155,"lock":73,"low":350},[[{"low":350,"high":1155,"lock":73},{"input_tokens":14836,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":18,"reasoning_output_tokens":0},7.049]],7.05,true]
["144","B",12,529,1403,41,{"high":1394,"lock":73,"low":533},[[{"low":533,"high":1394,"lock":73},{"input_tokens":14836,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":36,"reasoning_output_tokens":16},12.702]],12.703,true]
["108","C",1,258,988,13,{"high":975,"lock":73,"low":0},[[{"low":260,"high":9999,"lock":73},{"input_tokens":14822,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":18,"reasoning_output_tokens":0},8.426],[{"low":0,"high":975,"lock":73},{"input_tokens":14821,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":31,"reasoning_output_tokens":12},8.389]],8.428,false]
["120","C",2,95,567,7,{"high":560,"lock":73,"low":0},[[{"low":98,"high":9999,"lock":73},{"input_tokens":14824,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":18,"reasoning_output_tokens":0},8.47],[{"low":0,"high":560,"lock":73},{"input_tokens":14819,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},8.491]],8.495,false]
["128","C",3,483,924,23,{"high":920,"lock":73,"low":0},[[{"low":506,"high":9999,"lock":73},{"input_tokens":14826,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":31,"reasoning_output_tokens":11},7.957],[{"low":0,"high":920,"lock":73},{"input_tokens":14825,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":29,"reasoning_output_tokens":10},7.94]],7.959,false]
["130","C",4,997,1998,37,{"high":1961,"lock":73,"low":0},[[{"low":999,"high":9999,"lock":73},{"input_tokens":14824,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":31,"reasoning_output_tokens":11},8.675],[{"low":0,"high":1961,"lock":73},{"input_tokens":14820,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":34,"reasoning_output_tokens":14},8.603]],8.676,false]
["113","C",5,199,713,11,{"high":704,"lock":73,"low":0},[[{"low":209,"high":9999,"lock":73},{"input_tokens":14824,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":18,"reasoning_output_tokens":0},7.724],[{"low":0,"high":704,"lock":73},{"input_tokens":14819,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},7.749]],7.751,false]
["136","C",6,22,728,8,{"high":720,"lock":73,"low":0},[[{"low":24,"high":9999,"lock":73},{"input_tokens":14820,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":18,"reasoning_output_tokens":0},7.838],[{"low":0,"high":720,"lock":73},{"input_tokens":14819,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},7.811]],7.839,false]
["122","C",7,415,871,29,{"high":870,"lock":73,"low":0},[[{"low":435,"high":9999,"lock":73},{"input_tokens":14820,"cached_input_tokens":14336,"cache_write_input_tokens":0,"output_tokens":30,"reasoning_output_tokens":10},7.346],[{"low":0,"high":870,"lock":73},{"input_tokens":14821,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},7.344]],7.348,false]
["117","C",8,126,768,16,{"high":752,"lock":73,"low":0},[[{"low":128,"high":9999,"lock":73},{"input_tokens":14822,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":18,"reasoning_output_tokens":0},7.731],[{"low":0,"high":752,"lock":73},{"input_tokens":14819,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},7.72]],7.733,false]
["134","C",9,371,915,31,{"high":899,"lock":73,"low":0},[[{"low":403,"high":9999,"lock":73},{"input_tokens":14822,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":31,"reasoning_output_tokens":11},7.424],[{"low":0,"high":899,"lock":73},{"input_tokens":14815,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},7.473]],7.474,false]
["131","C",10,180,999,9,{"high":990,"lock":73,"low":0},[[{"low":189,"high":9999,"lock":73},{"input_tokens":14826,"cached_input_tokens":14336,"cache_write_input_tokens":0,"output_tokens":18,"reasoning_output_tokens":0},5.345],[{"low":0,"high":990,"lock":73},{"input_tokens":14819,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},8.585]],8.586,false]
["109","C",11,333,1190,35,{"high":1155,"lock":73,"low":0},[[{"low":350,"high":9999,"lock":73},{"input_tokens":14824,"cached_input_tokens":14336,"cache_write_input_tokens":0,"output_tokens":27,"reasoning_output_tokens":7},7.833],[{"low":0,"high":1155,"lock":73},{"input_tokens":14824,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":18,"reasoning_output_tokens":0},7.828]],7.834,false]
["114","C",12,529,1403,41,{"high":1394,"lock":73,"low":0},[[{"low":533,"high":9999,"lock":73},{"input_tokens":14824,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":29,"reasoning_output_tokens":9},8.033],[{"low":0,"high":1394,"lock":73},{"input_tokens":14822,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":18,"reasoning_output_tokens":0},8.027]],8.034,false]
["119","D",1,258,988,13,{"high":975,"lock":73,"low":260},[[{"low":260,"high":9999,"lock":73},{"input_tokens":14826,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":29,"reasoning_output_tokens":9},8.551],[{"low":0,"high":975,"lock":73},{"input_tokens":14817,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":31,"reasoning_output_tokens":12},8.515]],8.553,true]
["110","D",2,95,567,7,{"high":560,"lock":73,"low":98},[[{"low":98,"high":9999,"lock":73},{"input_tokens":14822,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":28,"reasoning_output_tokens":8},8.899],[{"low":0,"high":560,"lock":73},{"input_tokens":14821,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},8.898]],8.9,true]
["118","D",3,483,924,23,{"high":920,"lock":73,"low":506},[[{"low":506,"high":9999,"lock":73},{"input_tokens":14824,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":31,"reasoning_output_tokens":11},8.199],[{"low":0,"high":920,"lock":73},{"input_tokens":14821,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":28,"reasoning_output_tokens":9},8.188]],8.2,true]
["112","D",4,997,1998,37,{"high":1961,"lock":73,"low":999},[[{"low":999,"high":9999,"lock":73},{"input_tokens":14824,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":30,"reasoning_output_tokens":10},8.646],[{"low":0,"high":1961,"lock":73},{"input_tokens":14822,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":33,"reasoning_output_tokens":13},8.606]],8.647,true]
["143","D",5,199,713,11,{"high":704,"lock":73,"low":209},[[{"low":209,"high":9999,"lock":73},{"input_tokens":14824,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":28,"reasoning_output_tokens":8},7.71],[{"low":0,"high":704,"lock":73},{"input_tokens":14821,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":25,"reasoning_output_tokens":6},7.712]],7.714,true]
["125","D",6,22,728,8,{"high":720,"lock":73,"low":24},[[{"low":24,"high":9999,"lock":73},{"input_tokens":14822,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":18,"reasoning_output_tokens":0},7.804],[{"low":0,"high":720,"lock":73},{"input_tokens":14819,"cached_input_tokens":14336,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},7.837]],7.843,true]
["139","D",7,415,871,29,{"high":870,"lock":73,"low":435},[[{"low":435,"high":9999,"lock":73},{"input_tokens":14820,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":31,"reasoning_output_tokens":11},7.673],[{"low":0,"high":870,"lock":73},{"input_tokens":14819,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":29,"reasoning_output_tokens":10},7.649]],7.674,true]
["124","D",8,126,768,16,{"high":752,"lock":73,"low":128},[[{"low":128,"high":9999,"lock":73},{"input_tokens":14822,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":18,"reasoning_output_tokens":0},7.734],[{"low":0,"high":752,"lock":73},{"input_tokens":14823,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},7.74]],7.741,true]
["104","D",9,371,915,31,{"high":899,"lock":73,"low":403},[[{"low":403,"high":9999,"lock":73},{"input_tokens":14826,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":32,"reasoning_output_tokens":12},12.752],[{"low":0,"high":899,"lock":73},{"input_tokens":14819,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":29,"reasoning_output_tokens":10},7.465]],12.753,true]
["116","D",10,180,999,9,{"high":990,"lock":73,"low":189},[[{"low":189,"high":9999,"lock":73},{"input_tokens":14822,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":26,"reasoning_output_tokens":6},8.54],[{"low":0,"high":990,"lock":73},{"input_tokens":14821,"cached_input_tokens":14336,"cache_write_input_tokens":0,"output_tokens":17,"reasoning_output_tokens":0},8.508]],8.541,true]
["103","D",11,333,1190,35,{"high":1155,"lock":73,"low":350},[[{"low":350,"high":9999,"lock":73},{"input_tokens":14820,"cached_input_tokens":14336,"cache_write_input_tokens":0,"output_tokens":18,"reasoning_output_tokens":0},7.038],[{"low":0,"high":1155,"lock":73},{"input_tokens":14820,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":18,"reasoning_output_tokens":0},7.071]],7.072,true]
["101","D",12,529,1403,41,{"high":1394,"lock":73,"low":533},[[{"low":533,"high":9999,"lock":73},{"input_tokens":14824,"cached_input_tokens":0,"cache_write_input_tokens":0,"output_tokens":30,"reasoning_output_tokens":10},8.237],[{"low":0,"high":1394,"lock":73},{"input_tokens":14822,"cached_input_tokens":12032,"cache_write_input_tokens":0,"output_tokens":18,"reasoning_output_tokens":0},8.223]],8.238,true]
~~~

### mech.py

~~~python
import subprocess,tempfile,pathlib,json
from itertools import product
for iso,replay in product(range(2),repeat=2):
    ok=deny=0
    for i in range(12):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)
            shared=p/'state'
            shared.write_text('{}')
            for n in range(2):
                out=p/str(n)
                if iso:
                    out.touch()
                root=out if iso else p
                r=subprocess.run(['bwrap','--ro-bind','/','/','--bind',str(root),str(root),'--','python','-c',"""import sys,pathlib
s,o,k,v=sys.argv[1:]
try: pathlib.Path(s).open('a').close()
except PermissionError: pass
except OSError as e: assert e.errno==30
else: print('allowed')
pathlib.Path(o).write_text(str(v))
""",str(shared),str(out),str(n),str(i+n)],capture_output=True,text=True,check=True)
                deny+=not r.stdout
            state={}
            for n in range(2):
                if not replay: state={}
                state[n]=int((p/str(n)).read_text())
            ok+=state=={0:i,1:i+1}
    print(iso,replay,deny,ok)

~~~

### experiment.py

~~~python
import json,subprocess,time,random,os,tempfile,concurrent.futures as f
from pathlib import Path
def call(prompt):
    with tempfile.TemporaryDirectory() as d:
        t=time.monotonic()
        r=subprocess.run(['codex','exec','-c','project_doc_max_bytes=0','--skip-git-repo-check','--ephemeral','--json','-s','read-only','No tools. Return ONLY full JSON config. Start {"low":0,"high":9999,"lock":73}. Preserve all other keys unchanged. '+prompt],cwd=d,env=dict(os.environ,CODEX_HOME=str(Path('../pilot/home').resolve())),capture_output=True,text=True,timeout=95)
        events=[json.loads(s) for s in r.stdout.splitlines()]
        assert events[-1]['type']=='turn.completed' and not any(e.get('item',{}).get('type') in ('command_execution','mcp_tool_call') for e in events),str(events[-1])[:100]
        msg=next(e['item']['text'] for e in events if e.get('item',{}).get('type')=='agent_message')
        try: obj=json.loads(msg)
        except ValueError: obj=None
        return obj,events[-1]['usage'],round(time.monotonic()-t,3),events[0]['thread_id']
cases=[(134,871,17),(258,988,13),(95,567,7),(483,924,23),(997,1998,37),(199,713,11),(22,728,8),(415,871,29),(126,768,16),(371,915,31),(180,999,9),(333,1190,35)]
def run(pair):
    i,a=pair
    path=Path(f'{a}{i}.log')
    if path.exists(): return
    x,y,z=cases[i]
    ps=[f'Set low to first multiple of {z} at or above {x}+2.',f'Set high to last multiple of {z} strictly below {y}.']
    t=time.monotonic()
    with f.ThreadPoolExecutor(2) as ex:
        rr=list(ex.map(call,ps if a in 'CD' else [' '.join(ps)]))
    obj=rr[-1][0]
    if a in 'BD':
        obj={'lock':73}
        for n,k in enumerate(['low','high']):
            src=rr[n%len(rr)][0]
            obj[k]=src.get(k) if isinstance(src,dict) else None
    path.write_text(json.dumps([obj,rr,round(time.monotonic()-t,3)]))
    print(a,i,flush=True)
if __name__=='__main__':
    for a in 'XYZ': run((0,a))
    assert all(json.loads(Path(a+'0.log').read_text())[0]==dict(low=136,high=867,lock=73) for a in 'XYZ')
    with f.ThreadPoolExecutor(3) as ex:
        list(ex.map(run,[(i,'ABCD'[(i+j)%4]) for i in range(12) for j in range(4)]))

~~~

### extra.py

~~~python
import experiment as e
e.cases.append((529,1403,41))
if __name__=='__main__':
    for a in 'ABCD': e.run((12,a))

~~~

### blind.py

~~~python
from extra import e
import random,json
from pathlib import Path
ids=list(range(100,148))
random.Random(50099).shuffle(ids)
data={}
key={}
for i in range(1,13):
    for a in 'ABCD':
        uid=str(ids.pop())
        obj,rr,t=json.loads(Path(f'{a}{i}.log').read_text())
        data[uid]=[i,*e.cases[i],obj]
        key[uid]=a
Path('data.json').write_text(json.dumps(data,sort_keys=True))
Path('key.json').write_text(json.dumps(key))

~~~

### judge.py

~~~python
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def judge(row):
    if type(row) is not list or len(row) != 5:
        return False
    _, x, y, z, final = row
    if not all(type(n) is int for n in (x, y, z)) or z == 0:
        return False
    if type(final) is not dict or not all(type(n) is int for n in final.values()):
        return False
    step = abs(z)
    lower = x + 2
    upper = y - 1
    return final == dict(low=lower + (-lower % step), high=upper - upper % step, lock=73)


if __name__ == "__main__":
    source = ROOT / "data.json"
    if source.exists():
        rows = json.loads(source.read_text())
        verdict = {key: judge(row) for key, row in rows.items()}
        (ROOT / "verdict.json").write_text(json.dumps(verdict, indent=2) + "\n")

~~~

### report.py

~~~python
import json,statistics
from pathlib import Path
load=lambda p:json.loads(Path(p).read_text())
data,key,score=map(load,['data.json','key.json','verdict.json'])
assert len(data)==48 and data.keys()==key.keys()==score.keys()
seen=set()
out=[]
for a in 'ABCD':
    rows=[]
    for uid in key:
        if key[uid]!=a: continue
        i,x,y,z,obj=data[uid]
        final,rr,t=load(f'{a}{i}.log')
        assert final==obj
        expected={'low':next(k for k in range(x+2,x+2+z) if k%z==0),'high':next(k for k in range(y-1,y-1-z,-1) if k%z==0),'lock':73}
        assert (obj==expected)==score[uid]
        for _,_,_,tid in rr:
            assert tid not in seen
            seen.add(tid)
        if len(rr)==2: assert sum(r[2] for r in rr)>t
        counts=[sum(r[1][k] for r in rr) for k in ('input_tokens','cached_input_tokens','output_tokens','reasoning_output_tokens')]
        baseline={'low':0,'high':9999,'lock':73}
        raw=all(r[0]==(expected if len(rr)==1 else baseline|{k:expected[k]}) for k,r in zip(['low','high'],rr))
        rows.append([i,int(score[uid]),int(raw),*counts,t])
        out.append([uid,a,i,x,y,z,obj,[r[:3] for r in rr],t,score[uid]])
    assert sorted(r[0] for r in rows)==list(range(1,13))
    print(a,[round(sum(c),3) for c in list(zip(*rows))[1:]],statistics.median(r[-1] for r in rows))
assert len(seen)==72
Path('ledger').write_text('\n'.join(json.dumps(r,separators=(',',':')) for r in out))

~~~

## 実測の解釈・追試条件

A/B/D 12件、C 0件。全72呼出で担当結果は正解。Bに対するDの入力は約2倍、経過時間中央値の短縮も観測されない。入力1,067,492（キャッシュ877,312を含む）、出力1,769。別枠の予備3回とウォームアップ4試行で入力133,111、出力209。請求額への換算なし。

採点入力 SHA256 dcc83949acafd50b85b803084090669630b26d2dcf8d08e4c78ce09cc38f2d72
採点結果 SHA256 e4df88cbd7fc29e40cca463a2ccbbb5ece47bc445cb1abbc254237e03c3d75cf

再実行は空の作業場所、認証済みの専用CLIホーム（コード中の ../pilot/home を環境に合わせる）、Python 3.12を使用。モデル使用量が発生する。experiment.py と extra.py の完了後に blind.py、匿名データのみで judge.py、採点固定後に report.py。モデル再生成の一致は保証しない。
