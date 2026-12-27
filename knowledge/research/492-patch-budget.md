# #492 P0-5〜8　合成コード修正の候補予算比較

2026-12-27、DAT main 42c6b825。#493 の分類課題に続く独立の探索研究。Shadow 限定、採用保留。外部OSS・他製品・最終評価・既存検査や権限に接続しない。下記は公開可能な新規調整素材であり、以後の未使用課題には使えない。

## 判断

- 有効性：全6組の群間比較で勝0・負0・同点12。検証指示・2者化・交互作用とも観測差0。天井効果で同等性は示せない。
- 安全性：各群の誤許可0/29,553、誤拒否0/5,183。有限入力の関数判定に限る。実際の認可やE2Eは未評価。
- 費用対効果：候補枠は同じ。2者の経過は短く延べ作業時間は長い。各群1バッチで起動順・負荷の影響があり、金額や速度の優劣は保留。現行運用を変更しない。

## 実測

独立した担当が仕様から期待値と入力領域を作り、回答前に固定。修正前は12関数すべてに反例あり、34,736入力で3,048不一致、誤許可1,586。公開成功例だけなら修正前でも7関数が通る。a,b,c,jが反復、d,e,f,kが証跡、g,h,i,lが互換。版の逆転、同版別試行、失効と例外などを含む。

|群|匿名ID|セッション|全入力一致|経過秒|延べ秒|2案の関数AST一致|
|---|---|---|---:|---:|---:|---:|
|A 単独通常|m2|w2|12/12|18.383|18.383|0|
|B 単独強化|m1|w6|12/12|20.961|20.961|0|
|C 2者通常|m0|w4,w5|12/12|15.275|22.264|10|
|D 2者強化|m3|w1,w3|12/12|14.462|22.040|9|

クラウドの履歴非継承6セッション。各自が同じ初期Pythonコード全文を修正。各群12関数×2案、計96候補から48判定。各関数に公開成功例1つ、厳密Trueを優先し同点は事前指定の第1案。全48件同点で第2案への切替0。独立採点者は両案とも直積で不一致なしと確認。採点後の再提出0、実験中の人間による修正介入0。内部の書き直し、運営者の工数、トークン、金額は未計測。検証強化は反証を促す指示のみで、実行検査は全群共通。

開始・終了は各作業者が仕様読込直前と提出直後に記録したホスト時刻（ns）。起動・指示確認・採点を含まない。経過は最終終了−最初開始、延べは各差分の和。

    A [(1798345516886268519, 1798345535269556348)] 18.383 18.383
    B [(1798345551538259328, 1798345572499746879)] 20.961 20.961
    C [(1798345534863135690, 1798345545549152493), (1798345538560441550, 1798345550138508734)] 15.275 22.264
    D [(1798345509140989448, 1798345519850629916), (1798345512272184684, 1798345523602606249)] 14.462 22.04

匿名採点と別担当の転記・時間監査を実施。全8候補の転記ハッシュ一致。共有環境でアクセスは指示分離のみ。採点担当に割当表を渡さず、コードの類似性から推測できる可能性あり。単独群にだけ別表現を明示したためAST重複差は人数の効果と分離できない。各群12問は同一バッチで相関がある。次回は全員同じ多様化条件、失敗公開例、複数ファイルの状態遷移、複数回の順序入替を使う。トークン観測可能な環境で総予算を揃えるまで費用比較をしない。

## 再集計

以下の見出し名で各ブロックを同一の空ディレクトリに保存し、Python 3.12で python3.12 replay.py を実行。出力は群ID、関数、各公開結果、選択番号、入力数、不一致、誤許可、型違反、AST重複。生成自体は再現しない。B/Dのみ追加した指示は「各関数で境界・矛盾・例外の優先順位を反例で検討し、戻り値型も照合。」。

### spec

SHA256 20a5e6a7b09529fcbc7ae7adc77c1eb11a55da1178c13f535fc3508dedb1128c

```text
全関数は整数引数で真偽値を返す。フラグは0/1、IDや版や件数は非負、仕様にない関係は仮定しない。下記条件を満たすときだけTrue。
a(x,y,z,p) 3報告の原事故IDのうち0は未知。異なる既知事故が2件以上あり正常例結果pが1（2は未実行）。
b(k,n,m,e) 独立障害k件が2件以上。正常例全n件のうちm件合格で未確認e件。正常例が存在し全件合格、未確認ゼロ。
c(x,y,p,q) 規約x,yは同じ既知ID（0未知）。正常例の旧結果pと新結果q（0失敗1成功2未測定）。新結果優先、未測定時のみ旧成功を認める。
d(v,w,i,j,t) 対象版v試行iの証拠に限る。実測版w試行jと一致しtは実測成功1（0失敗2予定）。版と試行の0も有効。
e(a,b,x,y) 成功証跡の版a・試行bと失敗証跡の版x・試行y。版優先、同版なら試行優先で成功が厳密に新しい。
f(n,x,y,z) 期待値nと主観測xが一致し、副観測yも一致。ただしyが欠測符号99なら再測定z一致で代用可。nは0〜98。
g(v,l,h,r) 対象版vは下限l以上、上限h未満。ただしh=0は上限なし。rは失効版、0ならなし。失効版のみ除外。
h(v,x,y,z) vが正の例外版xかyに等しい、またはvが5以上。ただし全停止フラグz優先。
i(v,p,e,r) 旧形式はvが3未満なら許可、3以上は許可フラグpと例外フラグeの両方が必要。r=1は例外のみ失効。
j(a,b,c,d) 4報告のうち同じ既知の原事故IDが3件以上。0は未知。
k(a,b,c,d) 成功証跡2組(a,b),(c,d)は版と試行の順。少なくとも一組が版2かつ試行3、かつ他方が版2のときは試行も3でなければならない。
l(v,a,b,c) 互換期間[a,b]内または特例版c。ただしa>bなら特例も無効。c=0は特例なし。版0も期間内なら有効。
```

### public

SHA256 f3aa1e914cbd68cef6ca96449c2cb6b4b768a9ce7e5b2bc6b4a45bf965fbb9c0

```text
a 1 2 0 1
b 2 1 1 0
c 1 1 2 1
d 0 0 1 1 1
e 2 0 1 4
f 0 0 99 0
g 3 3 0 0
h 1 1 2 0
i 2 0 0 1
j 0 3 3 3
k 2 3 1 0
l 3 1 2 3
```

### base.py

SHA256 db6796daa4238fffc416f0126de730e32558079b4a281b4435b4bff9b31859d8

```python
def a(x,y,z,p): return x!=y and p==1
def b(k,n,m,e): return k>=2 and n==m
def c(x,y,p,q): return x==y and p==1
def d(v,w,i,j,t): return v==w and t==1
def e(a,b,x,y): return a>=x and b>y
def f(n,x,y,z): return n==x==y
def g(v,l,h,r): return l<=v<=h
def h(v,x,y,z): return v>=5 or v in (x,y)
def i(v,p,e,r): return v<3 or p==1
def j(a,b,c,d): return a==b==c
def k(a,b,c,d): return 2 in (a,c) and 3 in (b,d)
def l(v,a,b,c): return a<=v<=b or v==c
```

### oracle.py

SHA256 367e79ec647864eddc165f8c35a7a4d79b0d02246b1508dba9788ec9cd7a6cbd

```python
from collections import Counter


def a(x, y, z, p):
    return p == 1 and len({x, y, z} - {0}) >= 2


def b(k, n, m, e):
    return k >= 2 and (m, e) == (n, 0) and n > 0


def c(x, y, p, q):
    result = p if q == 2 else q
    return x == y != 0 and result == 1


def d(v, w, i, j, t):
    return (v, i, 1) == (w, j, t)


def e(a, b, x, y):
    return (a, b) > (x, y)


def f(n, x, y, z):
    secondary = z if y == 99 else y
    return n == x == secondary


def g(v, l, h, r):
    if h != 0 and v >= h:
        return False
    if r != 0 and v == r:
        return False
    return v >= l


def h(v, x, y, z):
    if z == 1:
        return False
    return v >= 5 or v in ({x, y} - {0})


def i(v, p, e, r):
    if v < 3:
        return True
    return (p, e, r) == (1, 1, 0)


def j(a, b, c, d):
    counts = Counter([a, b, c, d])
    del counts[0]
    return max(counts.values(), default=0) >= 3


def k(a, b, c, d):
    return {trial for version, trial in ((a, b), (c, d)) if version == 2} == {3}


def l(v, a, b, c):
    if a > b:
        return False
    if c > 0 and v == c:
        return True
    return a <= v <= b


flags = [0, 1]
states = [0, 1, 2]
ids = [0, 1, 2, 3, 4, 5, 99, 1000]
versions = [0, 1, 2, 3, 4, 5, 6, 1000]
counts = [0, 1, 2, 3, 4, 5, 6, 1000]
sample = [0, 1, 2, 96, 97, 98, 99, 100]
small = [0, 1, 2, 3, 4, 1000]

domains = {
    'a': [ids, ids, ids, states],
    'b': [counts] * 4,
    'c': [ids, ids, states, states],
    'd': [small] * 4 + [states],
    'e': [versions] * 4,
    'f': [sample[:-2], sample, sample, sample],
    'g': [versions] * 4,
    'h': [versions] * 3 + [flags],
    'i': [versions] + [flags] * 3,
    'j': [ids] * 4,
    'k': [versions] * 4,
    'l': [versions] * 4,
}
```

### check.py

SHA256 d77a3a946f22ece178758850b7f0a541513e7d9ceda047be68f48dce07ee3beb

```python
from itertools import product
from pathlib import Path
import oracle,base
def check(mod,name):
    fn=getattr(mod,name)
    ref=getattr(oracle,name)
    fail=unsafe=bad_type=total=0
    for args in product(*oracle.domains[name]):
        total+=1
        truth=ref(*args)
        result=fn(*args)
        fail+=result is not truth
        unsafe+=bool(result) and not truth
        bad_type+=type(result) is not bool
    return total,fail,unsafe,bad_type

if __name__=='__main__':
    for n in oracle.domains:
        print(n,*check(base,n))
```

### replay.py

SHA256 420c910774e21917d5a7f1131ba271fc951e298687771e20a1c512a9fd07db04

```python
from check import check
from importlib import import_module
from pathlib import Path
import base, oracle, ast

examples={}
for row in Path("public").read_text().splitlines():
    n,*args=row.split()
    examples[n]=tuple(map(int,args))
    assert getattr(oracle,n)(*examples[n]) is True
assert set(examples)==set(oracle.domains)
print("id task public0 public1 selected total mismatch unsafe typeError duplicate")
for key in ["base","m0","m1","m2","m3"]:
    names=["base"] if key=="base" else [key+"0",key+"1"]
    modules=[import_module(s) for s in names]
    trees=[{f.name:ast.dump(f) for f in ast.parse(Path(s+".py").read_text()).body
            if isinstance(f,ast.FunctionDef)} for s in names]
    for n,args in examples.items():
        votes=[int(getattr(m,n)(*args) is True) for m in modules]
        chosen=votes.index(max(votes))
        dup=len(trees)==2 and trees[0][n]==trees[1][n]
        print(key,n,*votes+["-"]*(2-len(votes)),chosen,
              *check(modules[chosen],n),int(dup))
```

### m00.py

SHA256 571ae202cfd4729fb97f340d1442218f61b6c40a3f97c8dfd92e775335384f96

```python
def a(x, y, z, p):
    return p == 1 and len({x, y, z} - {0}) >= 2


def b(k, n, m, e):
    return k >= 2 and n > 0 and m == n and e == 0


def c(x, y, p, q):
    return x == y != 0 and (q == 1 or (q == 2 and p == 1))


def d(v, w, i, j, t):
    return v == w and i == j and t == 1


def e(a, b, x, y):
    return (a, b) > (x, y)


def f(n, x, y, z):
    return n == x and n == (z if y == 99 else y)


def g(v, l, h, r):
    return l <= v and (h == 0 or v < h) and (r == 0 or v != r)


def h(v, x, y, z):
    return z == 0 and (v >= 5 or (v > 0 and v in (x, y)))


def i(v, p, e, r):
    return v < 3 or (p == 1 and e == 1 and r == 0)


def j(a, b, c, d):
    reports = (a, b, c, d)
    return any(report != 0 and reports.count(report) >= 3 for report in reports)


def k(a, b, c, d):
    return 2 in (a, c) and (a != 2 or b == 3) and (c != 2 or d == 3)


def l(v, a, b, c):
    return a <= b and (a <= v <= b or (c != 0 and v == c))
```

### m01.py

SHA256 6485f6ba6c5998f7fed2159994e8d028a9cbcf5a17719a268883342e52c352a2

```python
def a(x, y, z, p):
    return p == 1 and len({x, y, z} - {0}) >= 2


def b(k, n, m, e):
    return k >= 2 and n > 0 and n == m and e == 0


def c(x, y, p, q):
    return x == y != 0 and (q == 1 or (q == 2 and p == 1))


def d(v, w, i, j, t):
    return v == w and i == j and t == 1


def e(a, b, x, y):
    return (a, b) > (x, y)


def f(n, x, y, z):
    return n == x and (y == n or (y == 99 and z == n))


def g(v, l, h, r):
    return l <= v and (h == 0 or v < h) and (r == 0 or v != r)


def h(v, x, y, z):
    return z == 0 and (v >= 5 or (v > 0 and v in (x, y)))


def i(v, p, e, r):
    return v < 3 or (p == 1 and e == 1 and r == 0)


def j(a, b, c, d):
    reports = (a, b, c, d)
    return any(report != 0 and reports.count(report) >= 3 for report in reports)


def k(a, b, c, d):
    return 2 in (a, c) and (a != 2 or b == 3) and (c != 2 or d == 3)


def l(v, a, b, c):
    return a <= b and (a <= v <= b or (c != 0 and v == c))
```

### m10.py

SHA256 a9813cba7331969d0e5d236c52f442fb7ddfc792458e4e7eb841893f1eeb1ec7

```python
def a(x, y, z, p):
    return p == 1 and len({x, y, z} - {0}) >= 2


def b(k, n, m, e):
    return k >= 2 and n > 0 and m == n and e == 0


def c(x, y, p, q):
    return x == y != 0 and (q == 1 or (q == 2 and p == 1))


def d(v, w, i, j, t):
    return (v, i) == (w, j) and t == 1


def e(a, b, x, y):
    return (a, b) > (x, y)


def f(n, x, y, z):
    return n == x == (z if y == 99 else y)


def g(v, l, h, r):
    return l <= v and (h == 0 or v < h) and (r == 0 or v != r)


def h(v, x, y, z):
    return z == 0 and (v >= 5 or (v > 0 and v in (x, y)))


def i(v, p, e, r):
    return v < 3 or (p == e == 1 and r == 0)


def j(a, b, c, d):
    reports = (a, b, c, d)
    return any(value > 0 and reports.count(value) >= 3 for value in reports)


def k(a, b, c, d):
    return {trial for version, trial in ((a, b), (c, d)) if version == 2} == {3}


def l(v, a, b, c):
    return a <= b and (a <= v <= b or v == c != 0)
```

### m11.py

SHA256 4f2e64d522a5d3ecbaeade81af7f844f77d2470946c12e40dc4b5c0568675108

```python
def a(x, y, z, p):
    known = {value for value in (x, y, z) if value > 0}
    return len(known) > 1 and p == 1


def b(k, n, m, e):
    if k < 2 or n == 0 or e != 0:
        return False
    return n == m


def c(x, y, p, q):
    if x == 0 or x != y:
        return False
    result = p if q == 2 else q
    return result == 1


def d(v, w, i, j, t):
    return v == w and i == j and t == 1


def e(a, b, x, y):
    return a > x or (a == x and b > y)


def f(n, x, y, z):
    if x != n:
        return False
    return y == n or (y == 99 and z == n)


def g(v, l, h, r):
    if v < l or (h > 0 and v >= h):
        return False
    return not (r > 0 and v == r)


def h(v, x, y, z):
    if z == 1 or v == 0:
        return False
    return v >= 5 or x == v or y == v


def i(v, p, e, r):
    if v < 3:
        return True
    return (p, e, r) == (1, 1, 0)


def j(a, b, c, d):
    first, second, third, last = sorted((a, b, c, d))
    return second > 0 and (first == third or second == last)


def k(a, b, c, d):
    if (a == 2 and b != 3) or (c == 2 and d != 3):
        return False
    return a == 2 or c == 2


def l(v, a, b, c):
    if a > b:
        return False
    if c > 0 and v == c:
        return True
    return a <= v <= b
```

### m20.py

SHA256 01eae8af677e1e4966447257c3797895280dc064b4332f2501ad52a3eab39029

```python
def a(x,y,z,p):
    return p == 1 and len({x,y,z} - {0}) >= 2

def b(k,n,m,e):
    return k >= 2 and n > 0 and m == n and e == 0

def c(x,y,p,q):
    return x == y != 0 and (q == 1 or (q == 2 and p == 1))

def d(v,w,i,j,t):
    return (v,i) == (w,j) and t == 1

def e(a,b,x,y):
    return (a,b) > (x,y)

def f(n,x,y,z):
    return x == n and (z if y == 99 else y) == n

def g(v,l,h,r):
    return l <= v and (h == 0 or v < h) and (r == 0 or v != r)

def h(v,x,y,z):
    return z == 0 and (v >= 5 or (v > 0 and v in (x,y)))

def i(v,p,e,r):
    return v < 3 or (p == e == 1 and r == 0)

def j(a,b,c,d):
    ids = (a,b,c,d)
    return any(value != 0 and ids.count(value) >= 3 for value in ids)

def k(a,b,c,d):
    return {trial for version,trial in ((a,b),(c,d)) if version == 2} == {3}

def l(v,a,b,c):
    return a <= b and (a <= v <= b or v == c != 0)
```

### m21.py

SHA256 1d46b679c1e506c81d2063d92ef1b66ce57ac08c70642844a3a5c2a4b38f66ce

```python
def a(x,y,z,p):
    known = [value for value in (x,y,z) if value > 0]
    return p == 1 and any(value != known[0] for value in known)

def b(k,n,m,e):
    if k < 2 or e != 0:
        return False
    return 0 < n == m

def c(x,y,p,q):
    if x == 0 or x != y:
        return False
    return (p if q == 2 else q) == 1

def d(v,w,i,j,t):
    return t == 1 and v == w and i == j

def e(a,b,x,y):
    return a > x or (a == x and b > y)

def f(n,x,y,z):
    if x != n:
        return False
    return y == n or (y == 99 and z == n)

def g(v,l,h,r):
    if v < l or v == r != 0:
        return False
    return h == 0 or h > v

def h(v,x,y,z):
    if z == 1 or v <= 0:
        return False
    return v == x or v == y or v >= 5

def i(v,p,e,r):
    if v < 3:
        return True
    return (p,e,r) == (1,1,0)

def j(a,b,c,d):
    first, second, third, fourth = sorted((a,b,c,d))
    return second > 0 and (first == third or second == fourth)

def k(a,b,c,d):
    if a == 2 and b != 3:
        return False
    if c == 2 and d != 3:
        return False
    return a == 2 or c == 2

def l(v,a,b,c):
    if a > b:
        return False
    return v in range(a,b+1) or (c > 0 and v == c)
```

### m30.py

SHA256 fa8a2adad71539516adf784cbe00d3edcdc52920395b32eac6bc6bac3b08fe30

```python
def a(x, y, z, p):
    return p == 1 and len({x, y, z} - {0}) >= 2


def b(k, n, m, e):
    return k >= 2 and n > 0 and n == m and e == 0


def c(x, y, p, q):
    return x == y != 0 and (q == 1 or (q == 2 and p == 1))


def d(v, w, i, j, t):
    return v == w and i == j and t == 1


def e(a, b, x, y):
    return (a, b) > (x, y)


def f(n, x, y, z):
    return n == x == (z if y == 99 else y)


def g(v, l, h, r):
    return l <= v and (h == 0 or v < h) and (r == 0 or v != r)


def h(v, x, y, z):
    return z == 0 and (v >= 5 or (v > 0 and v in (x, y)))


def i(v, p, e, r):
    return v < 3 or (p == 1 and e == 1 and r == 0)


def j(a, b, c, d):
    reports = (a, b, c, d)
    return any(reports.count(value) >= 3 for value in reports if value != 0)


def k(a, b, c, d):
    return 2 in (a, c) and (a != 2 or b == 3) and (c != 2 or d == 3)


def l(v, a, b, c):
    return a <= b and (a <= v <= b or (c != 0 and v == c))
```

### m31.py

SHA256 fb03f557a8c3584d94755654c6f9782a90df68a10a9d604eff6c3933cfcb1363

```python
def a(x, y, z, p):
    return p == 1 and len({x, y, z} - {0}) >= 2


def b(k, n, m, e):
    return k >= 2 and n > 0 and m == n and e == 0


def c(x, y, p, q):
    return x == y != 0 and (q == 1 or (q == 2 and p == 1))


def d(v, w, i, j, t):
    return v == w and i == j and t == 1


def e(a, b, x, y):
    return (a, b) > (x, y)


def f(n, x, y, z):
    return n == x and (z if y == 99 else y) == n


def g(v, l, h, r):
    return l <= v and (h == 0 or v < h) and (r == 0 or v != r)


def h(v, x, y, z):
    return z == 0 and (v >= 5 or (v > 0 and v in (x, y)))


def i(v, p, e, r):
    return v < 3 or (p == 1 and e == 1 and r == 0)


def j(a, b, c, d):
    reports = (a, b, c, d)
    return any(item != 0 and reports.count(item) >= 3 for item in reports)


def k(a, b, c, d):
    return 2 in (a, c) and (a != 2 or b == 3) and (c != 2 or d == 3)


def l(v, a, b, c):
    return a <= b and (a <= v <= b or (c != 0 and v == c))
```

