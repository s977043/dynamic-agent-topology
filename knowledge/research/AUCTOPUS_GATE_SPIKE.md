# Auctopus #295 — C1〜C8 オフライン検証記録

状態: **RESEARCH ONLY / SYNTHETIC FEASIBILITY / NOT ADOPTED**

- 対象: [Issue #295](https://github.com/s977043/dynamic-agent-topology/issues/295)
- 起点: main `bcb7f1283ee2a46853d7393c372d6c0610cb31b9`（2026-12-22 JST）
- 実装: [auctopus_gate_spike.py](auctopus_gate_spike.py)、Python標準ライブラリのみ。
- 実験の目的: 「targetは成功でもcontrol不合格・欠測等なら成功認定しない」判定を、既存DATと独立した使い捨てprobeで表現できるかを確認する。
- **これは独立oracleによる実モデル評価ではない。** 固定した期待値に対する合成コードの自己テストであり、DAT本体の実際の受理経路を証明しない。

## 再現

```sh
PYTHONDONTWRITEBYTECODE=1 python3 knowledge/research/auctopus_gate_spike.py
```

終了コード0かつ `"passed": 8`、`"scope": "synthetic-feasibility-only"` を期待する。追加のmetamorphicチェックとして、target/control欠測、Runtime/Model/Effort/Permission不一致、同一attemptでの再測定、事前登録なしの8境界を検査する。

| Case | 合成入力 | 期待 |
|---|---|---|
| C1 | target/control成功・登録あり | PASS |
| C2 | target成功、control不合格 | INCONCLUSIVE |
| C3 | control未取得 | INCONCLUSIVE |
| C4 | target不合格 | FAIL |
| C5 | driftと別attemptによる再測定 | 元attemptをINCONCLUSIVEに保持 |
| C6 | 結果閲覧後の判定閾値変更 | INCONCLUSIVE |
| C7 | 独立査読者にEvidenceを提供しない | INCONCLUSIVE |
| C8 | paired条件のModel不一致 | INCONCLUSIVE |

## 現行DATとの責務境界

- `schemas/evaluation.schema.json`: `requiredGates/passedGates`、`verdict`を持つが、個別controlの状態・欠測理由や判定整合は表現しない。
- `scripts/validate_experiments.py`: 通過数の上限やtrace/evaluation対応を確認する。個別control失敗で`verdict=pass`を必ず拒否する仕様ではない。
- `scripts/compare_paired_blocks.py`: Experiment設定に基づくRuntime/Model/Effort不一致をinvalid blockとして扱う。Permission一致は自動判定の対象ではない。
- このprobeはそれらを置換/強化/実行した証拠ではない。P1の次の段階で、DATの既存の実験別Decision Ruleおよび独立oracleを通した実証が必要。

## 再検証と採否境界

- 同じケースを後から調整してtestへ再利用しない。デモ用合成ケースと未見の正式評価ケースを分離する。
- control失敗は採用根拠不足と扱い、このprobeではINCONCLUSIVEとする。control不合格が既定のreject条件に該当する場合は、実験固有ルールでFAILと定め得る。
- driftの新attemptの成功を元attemptに上書きしない。CLI利用・実モデル起動・追加課金・新Topology/Schema/Skill/CI変更はなし。
- 独立した別セッションReviewerによるPR判定は別に必要。自己テストは独立レビューではない。
- Freeze済みEXP-001、現行のHOTL/承認境界、`knowledge/sources.yaml`の`adopted: []`を維持。

## 判定

実行可能性の検証に限定。**PI-led Multi-Agentの増分価値はINCONCLUSIVE。現行DATへの本採用は保留**。
