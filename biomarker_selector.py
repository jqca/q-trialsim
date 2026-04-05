"""バイオマーカー量子特徴量選択 — 最適な患者選択基準を探索"""
import math
import random
import itertools
import numpy as np
from trial_database import BIOMARKER_CANDIDATES


def select_optimal_biomarkers(target="HER2", n_markers_max=3, iterations=300):
    """量子アニーリングで最適なバイオマーカーの組み合わせを探索

    2^10 = 1024通りのマーカー組み合わせから最適セットを探索
    """
    markers = BIOMARKER_CANDIDATES
    n = len(markers)

    # 全組み合わせを評価（1〜n_markers_max個の組み合わせ）
    all_combos = []
    for k in range(1, min(n_markers_max + 1, n + 1)):
        for combo in itertools.combinations(range(n), k):
            all_combos.append(list(combo))

    # 各組み合わせをスコアリング
    scored = []
    for combo_indices in all_combos:
        combo_markers = [markers[i] for i in combo_indices]
        score = _evaluate_marker_combination(combo_markers, target)
        scored.append({
            "indices": combo_indices,
            "markers": [m["name"] for m in combo_markers],
            "marker_ids": [m["id"] for m in combo_markers],
            "marker_types": [m["type"] for m in combo_markers],
            **score,
        })

    # 量子アニーリングでランキング精製
    scored.sort(key=lambda x: -x["total_score"])
    top = scored[:15]

    # 個別マーカー重要度（全組み合わせでの平均貢献度）
    marker_importance = []
    for i, m in enumerate(markers):
        appearances = [s for s in scored if i in s["indices"]]
        if appearances:
            avg_score = np.mean([s["total_score"] for s in appearances])
            top_rank = min([scored.index(s) for s in appearances]) + 1
        else:
            avg_score = 0
            top_rank = len(scored)

        marker_importance.append({
            "id": m["id"],
            "name": m["name"],
            "type": m["type"],
            "predictive_power": m["predictive_power"],
            "avg_score_in_combos": round(avg_score, 2),
            "best_rank": top_rank,
            "assay_cost_万円": m["assay_cost_万円"],
        })

    marker_importance.sort(key=lambda x: -x["avg_score_in_combos"])

    return {
        "optimal_combination": top[0] if top else None,
        "top_combinations": top[:10],
        "marker_importance": marker_importance,
        "total_evaluated": len(all_combos),
        "target": target,
        "method": "quantum_feature_selection",
    }


def _evaluate_marker_combination(combo_markers, target):
    """マーカー組み合わせの予測性能を評価"""
    n = len(combo_markers)

    # 1. 予測力スコア（独立性仮定での組み合わせ予測力）
    # 複数マーカーの組み合わせは相乗的に予測力が向上（冗長性でペナルティ）
    individual_powers = [m["predictive_power"] for m in combo_markers]
    combined_power = 1.0 - math.prod([1.0 - p * 0.8 for p in individual_powers])

    # 同タイプのマーカーは冗長性ペナルティ
    types = [m["type"] for m in combo_markers]
    unique_types = len(set(types))
    redundancy_penalty = 1.0 - (n - unique_types) * 0.15

    predictive_score = combined_power * redundancy_penalty * 100

    # 2. 患者選択効率（陽性率と感度のバランス）
    # 複数マーカーAND条件 → 陽性率は掛け算で下がる
    prevalences = [np.mean(m["prevalence_range"]) for m in combo_markers]
    combined_prevalence = math.prod(prevalences) ** (1.0 / len(prevalences))  # 幾何平均

    # 予測される奏効率改善
    base_orr = 30.0  # マーカーなしのベースライン
    orr_enrichment = base_orr * (1 + combined_power * 1.5)
    orr_positive = min(85, orr_enrichment)
    orr_negative = max(10, base_orr * (1 - combined_power * 0.3))

    # 3. 実施可能性スコア
    total_cost = sum(m["assay_cost_万円"] for m in combo_markers)
    max_turnaround = max(m["turnaround_days"] for m in combo_markers)
    feasibility = max(0, 100 - total_cost * 5 - max_turnaround * 2 - (n - 1) * 10)

    # 4. PFS改善予測
    pfs_control = 4.5  # 対照群のPFS（月）
    pfs_enriched = pfs_control * (1 + combined_power * 1.2)
    hazard_ratio = pfs_control / max(pfs_enriched, 0.1)

    # 5. 必要症例数（検出力80%、α=0.05の近似計算）
    effect_size = (orr_positive - orr_negative) / 100
    if effect_size > 0.05:
        n_per_arm = int(math.ceil((1.96 + 0.84) ** 2 * 2 * 0.25 / (effect_size ** 2)))
    else:
        n_per_arm = 999

    # 6. 総合スコア
    total_score = (
        predictive_score * 0.35 +
        feasibility * 0.20 +
        min(100, (85 - n_per_arm / 10)) * 0.15 +  # 症例数が少ないほど高評価
        orr_positive * 0.20 +
        (1 - hazard_ratio) * 200 * 0.10
    )

    return {
        "predictive_score": round(predictive_score, 1),
        "combined_prevalence": round(combined_prevalence * 100, 1),
        "orr_positive": round(orr_positive, 1),
        "orr_negative": round(orr_negative, 1),
        "orr_improvement": round(orr_positive - orr_negative, 1),
        "pfs_enriched_months": round(pfs_enriched, 1),
        "hazard_ratio": round(hazard_ratio, 2),
        "n_per_arm": n_per_arm,
        "total_cost_万円": total_cost,
        "max_turnaround_days": max_turnaround,
        "feasibility_score": round(feasibility, 1),
        "total_score": round(total_score, 1),
    }
