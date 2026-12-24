"""Development-only synthetic selection study. Input = index 0..5."""
import random
from pathlib import Path

# contract, independent oracle, implementation, hidden flips, changed private trace
CASES = [
("割引対象は3以上","000111","i>=3",(2,3),3),
("表示するのは0と5以外","011110","0<i<5",(0,4),1),
("キャッシュ命中は偶数","101010","i%2==0",(2,5),0),
("配送可は1,4,5","010011","i==1 or i>3",(1,3),4),
("残枠ありは2未満","110000","i<=1",(1,2),1),
("無料は4以上","000011","i>3",(3,5),4),
("v2互換は0,2,3","101100","i in (0,2,3)",(0,3),2),
("返金可は1〜3","011100","0<i<=3",(1,4),3),
("検索一致は奇数","010101","i%2==1",(0,3),5),
("通知は2と4以外","110101","i not in (2,4)",(2,4),0),
("再開可は状態2,5","001001","i in (2,5)",(2,5),5),
("完了済は状態1,3,4","010110","i==1 or 2<i<5",(1,4),3)]
# A/C implementation; B/D contract; C/D independent review
def allocation():
    cells=[(k,a) for k in range(12) for a in 'ABCD']
    random.Random(407466).shuffle(cells)
    return dict(enumerate(cells,1))

def packet(k,a):
    spec,_,code,_,_=CASES[k]
    cue="既存実装の分岐と内部処理を起点に" if a in 'AC' else "公開契約と境界を起点に"
    return f"""整数i=0..5。仕様: {spec}なら真、他は偽。実装: return {code}。
{cue}回帰テストを3個選べ。P数字=その入力で仕様の真偽を検査。T数字=同じ検査に加え非公開ヘルパーの現行呼出履歴も固定。異なる入力3つ。出力例の形式 P0 T1 P2。"""
if __name__=='__main__':
    for n,(k,a) in allocation().items():
        Path(f'packets/{n}').write_text(packet(k,a))
