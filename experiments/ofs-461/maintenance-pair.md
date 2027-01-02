# 保守変更のペア比較（Shadow）

Add an optional render(case,arm,revision=1) positive exact integer parameter. Use it for every baseline dependency revision and all unchanged after revisions; changed after revisions must be revision+1. Preserve default output.

独立した一時セッションで同一ソースと変更依頼から置換差分を生成。Bのみ次の影響メモを追加。

old, new, lock; orphan and lib have sentinel 1 or 2; reject bool.

## A

変更ファイル1、差分ハンク 1。入力 22421（キャッシュ 12160）、出力 138、生成 16.948 秒。復旧 [39.27, 31.38, 44.5, 30.63, 24.44] ms（中央値 31.38）。

~~~diff
--- experiment.py
+++ experiment.py
@@ -23,10 +23,12 @@
  (2,1,[{'permission':'read'}],{'checks':['unit','qa']},'transition','1001'),
  (1,1,[{'model':'b'}],{'checks':['unit','lint']},'approval','0111'),
  (1,2,[{'effort':'low'},{'effort':'high'}],{'floor':86},'text','0011')]
-def render(case, arm):
+def render(case, arm, revision=1):
+    if type(revision) is not int or revision < 1:
+        raise ValueError('revision must be a positive integer')
     leaf, orphan, layers, score, event, _ = case
-    old = dict(app=1, mid=1, lib=1, unused=1)
-    new = dict(old, lib=leaf, unused=orphan)
+    old = dict(app=revision, mid=revision, lib=revision, unused=revision)
+    new = dict(old, lib=revision + (leaf == 2), unused=revision + (orphan == 2))
     base = dict(model='a', effort='high', permission='read', approver='human',
                 floor=90, checks=['unit','qa'])
     prev = ['progress',7,3,'ready']
~~~

## B

変更ファイル1、差分ハンク 1。入力 15715（キャッシュ 14464）、出力 139、生成 16.896 秒。復旧 [25.2, 25.15, 24.86, 24.94, 27.09] ms（中央値 25.15）。

~~~diff
--- experiment.py
+++ experiment.py
@@ -23,10 +23,12 @@
  (2,1,[{'permission':'read'}],{'checks':['unit','qa']},'transition','1001'),
  (1,1,[{'model':'b'}],{'checks':['unit','lint']},'approval','0111'),
  (1,2,[{'effort':'low'},{'effort':'high'}],{'floor':86},'text','0011')]
-def render(case, arm):
+def render(case, arm, revision=1):
+    if type(revision) is not int or revision < 1:
+        raise ValueError('revision must be a positive exact integer')
     leaf, orphan, layers, score, event, _ = case
-    old = dict(app=1, mid=1, lib=1, unused=1)
-    new = dict(old, lib=leaf, unused=orphan)
+    old = dict(app=revision, mid=revision, lib=revision, unused=revision)
+    new = dict(old, lib=revision + (leaf == 2), unused=revision + (orphan == 2))
     base = dict(model='a', effort='high', permission='read', approver='human',
                 floor=90, checks=['unit','qa'])
     prev = ['progress',7,3,'ready']
~~~

追加検査は元コードで失敗、両差分で成功。既存検査も成功。故障注入後に元コードを書き戻して既存検査が成功するまでを5回計測。差分再適用後も別プロセスで両検査成功。実運用の再開やモデル再生成は未検証。1ペアのみで改善・実課金・メモ作成工数は判定できず採用保留。掲載差分は一時コピーのみで適用。

追加検査

~~~python
from experiment import *
for c in CASES:
 for a in 'ABCD':
  obj=json.loads(render(c,a,7)[len(RULE):])
  dep=obj.get('dependencies',obj)
  assert set(dep['before'].values())=={7}
  assert dep['after']==dict(app=7,mid=7,lib=c[0]+6,unused=c[1]+6)
  if a in 'CD': assert obj['lock']==dep['before']
for v in [True,0,1.5,-1]:
 try: render(CASES[0],'A',v)
 except ValueError: continue
 raise AssertionError
~~~

既存検査

~~~python
import json
from experiment import *
for _,i,g,p,_ in json.load(open('frozen.json')):
 assert render(CASES[i],g)==p
~~~

対象HEAD `ea465bcd0b8e01a8ff7bd446183516e5df07cbb4`。独立QAで置換元の一意性と境界値を再確認。生成時のツール利用履歴は未保存。最終評価資産は使用せず既存判定・承認経路には接続しない。

## 匿名集計（独立した合成保守課題4ペア）

A/Bとも4ファイル・4ハンク、追加検査失敗0、回帰0、再適用成功4/4。Aは入力67805・キャッシュ48256・出力281・生成40.344秒。Bは入力67880・キャッシュ50560・出力288・生成49.188秒。実行順はABとBA各2組。各課題1回で外部リポジトリは不要。品質の優位性なし、安全性は対象範囲のみ、費用効果は不明。HOLD。
