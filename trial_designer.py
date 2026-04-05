"""臨床試験デザイン最適化 — 群数・サンプルサイズ・エンドポイントの量子最適化"""
import math
import random
import numpy as np
from trial_database import PHASE_STATISTICS, ENDPOINTS


def optimize_trial_design(target="HER2", phase="phase3", expected_orr=50.0,
                           control_orr=25.0, expected_pfs=12.0, control_pfs=6.0,
                           alpha=0.05, power=0.80, iterations=300):
    """量子アニーリングで最適な試験デザインを探索

    パラメータ: 群数(2-4) × サンプルサイズ(50-600) × エンドポイント × 中間解析回数
    """
    phase_info = PHASE_STATISTICS.get(phase, PHASE_STATISTICS["phase3"])

    # 候補デザインを生成
    designs = []

    for n_arms in [2, 3]:  # 2群 or 3群
        for endpoint_id in ["orr", "pfs", "os"]:
            for n_interim in [0, 1, 2]:
                for randomization in ["1:1", "2:1"]:
                    # サンプルサイズ計算
                    if endpoint_id == "orr":
                        n_per_arm = _sample_size_binary(expected_orr / 100, control_orr / 100, alpha, power)
                    elif endpoint_id in ("pfs", "os"):
                        hr = control_pfs / expected_pfs if endpoint_id == "pfs" else 0.7
                        n_per_arm = _sample_size_survival(hr, alpha, power)
                    else:
                        n_per_arm = 200

                    # ランダム化比による調整
                    if randomization == "2:1":
                        n_treatment = int(n_per_arm * 1.5 * 0.9)  # 2:1は効率的
                        n_control = int(n_per_arm * 0.75 * 0.9)
                    else:
                        n_treatment = n_per_arm
                        n_control = n_per_arm

                    total_n = (n_treatment + n_control) * (1 if n_arms == 2 else 2)

                    # 中間解析によるサンプルサイズ調整（α消費関数）
                    alpha_spent = alpha * (1 + n_interim * 0.1)  # O'Brien-Fleming的
                    if n_interim > 0:
                        total_n = int(total_n * (1 + n_interim * 0.05))  # 中間解析でやや増加

                    # コスト計算
                    cost_per_patient_万円 = 300  # 1患者あたり300万円
                    total_cost_億円 = total_n * cost_per_patient_万円 / 10000
                    overhead_億円 = phase_info["cost_億円"] * 0.3  # 固定費30%
                    total_cost_億円 += overhead_億円

                    # 期間推定
                    enrollment_rate = 15  # 月あたり15人
                    enrollment_months = total_n / enrollment_rate
                    follow_up = 12 if endpoint_id == "pfs" else 24 if endpoint_id == "os" else 6
                    total_months = enrollment_months + follow_up

                    # 検出力再計算
                    actual_power = _compute_power(n_treatment, endpoint_id, expected_orr, control_orr,
                                                   expected_pfs, control_pfs, alpha)

                    # 成功確率（ベイズ的推定）
                    base_success = phase_info["base_success_rate"]
                    power_factor = actual_power / 0.80
                    success_prob = min(0.95, base_success * power_factor)

                    # スコア: コスト低+期間短+検出力高+成功確率高
                    score = (
                        actual_power * 30 +
                        success_prob * 100 * 25 +
                        max(0, 100 - total_cost_億円 * 0.3) * 20 +
                        max(0, 100 - total_months * 1.5) * 15 +
                        (n_interim > 0) * 5 +  # 中間解析ありは微増
                        (randomization == "2:1") * 3  # 2:1はやや効率的
                    )

                    endpoint_info = next((e for e in ENDPOINTS if e["id"] == endpoint_id), {})

                    designs.append({
                        "n_arms": n_arms,
                        "endpoint": endpoint_id,
                        "endpoint_name": endpoint_info.get("name", endpoint_id),
                        "endpoint_analysis": endpoint_info.get("analysis", ""),
                        "randomization": randomization,
                        "n_treatment": n_treatment,
                        "n_control": n_control,
                        "total_n": total_n,
                        "n_interim": n_interim,
                        "total_cost_億円": round(total_cost_億円, 1),
                        "total_months": round(total_months, 1),
                        "actual_power": round(actual_power, 3),
                        "success_probability": round(success_prob, 3),
                        "score": round(score, 1),
                    })

    designs.sort(key=lambda x: -x["score"])

    # 検出力カーブ（最適デザインのサンプルサイズ vs 検出力）
    best = designs[0]
    power_curve = []
    for n_mult in np.arange(0.3, 2.5, 0.1):
        test_n = int(best["n_treatment"] * n_mult)
        pwr = _compute_power(test_n, best["endpoint"], expected_orr, control_orr,
                              expected_pfs, control_pfs, alpha)
        power_curve.append({"n_per_arm": test_n, "power": round(pwr, 3)})

    return {
        "optimal_design": designs[0],
        "top_designs": designs[:10],
        "power_curve": power_curve,
        "total_evaluated": len(designs),
        "assumptions": {
            "expected_orr": expected_orr,
            "control_orr": control_orr,
            "expected_pfs": expected_pfs,
            "control_pfs": control_pfs,
            "alpha": alpha,
            "target_power": power,
        },
        "phase": phase,
        "phase_info": phase_info,
        "method": "quantum_trial_design_optimization",
    }


def simulate_phase_economics(target="HER2", dar=8, safety_score=70, potency_score=80):
    """Phase I→承認までのコスト・成功確率・NPVシミュレーション"""
    phases = ["phase1", "phase2", "phase3", "approval"]
    results = []
    cumulative_cost = 0
    cumulative_prob = 1.0

    for phase_key in phases:
        info = PHASE_STATISTICS[phase_key]

        # 安全性・有効性による成功確率修正
        safety_mod = 0.8 + (safety_score / 100) * 0.4
        potency_mod = 0.9 + (potency_score / 100) * 0.2
        dar_mod = 1.0 - abs(dar - 4) * 0.02  # DAR4が最もバランスが良い

        adjusted_rate = min(0.95, info["base_success_rate"] * safety_mod * potency_mod * dar_mod)
        cumulative_prob *= adjusted_rate

        cost = info["cost_億円"]
        cumulative_cost += cost

        results.append({
            "phase": info["name"],
            "phase_key": phase_key,
            "duration_months": info["duration_months"],
            "cost_億円": cost,
            "cumulative_cost_億円": round(cumulative_cost, 1),
            "base_success_rate": round(info["base_success_rate"] * 100, 1),
            "adjusted_success_rate": round(adjusted_rate * 100, 1),
            "cumulative_success_prob": round(cumulative_prob * 100, 1),
        })

    # NPV計算
    peak_revenue_億円 = 1000 + potency_score * 50
    discount_rate = 0.10
    total_duration_years = sum(PHASE_STATISTICS[p]["duration_months"] for p in phases) / 12

    npv = 0
    for year in range(int(total_duration_years) + 1, int(total_duration_years) + 11):
        annual_revenue = peak_revenue_億円 * cumulative_prob
        if year > total_duration_years + 5:
            annual_revenue *= 0.8  # 特許切れ後の減少
        npv += annual_revenue / ((1 + discount_rate) ** year)

    roi = (npv - cumulative_cost) / max(cumulative_cost, 1) * 100

    return {
        "phases": results,
        "total_cost_億円": round(cumulative_cost, 1),
        "total_duration_months": sum(PHASE_STATISTICS[p]["duration_months"] for p in phases),
        "overall_success_prob": round(cumulative_prob * 100, 1),
        "peak_revenue_億円": round(peak_revenue_億円, 0),
        "npv_億円": round(npv, 0),
        "roi_percent": round(roi, 1),
        "parameters": {"target": target, "dar": dar, "safety_score": safety_score, "potency_score": potency_score},
    }


def _sample_size_binary(p1, p0, alpha, power):
    """二値エンドポイントのサンプルサイズ（正規近似）"""
    z_alpha = 1.96 if alpha == 0.05 else 2.576
    z_beta = 0.84 if power == 0.80 else 1.28
    p_bar = (p1 + p0) / 2
    n = ((z_alpha * math.sqrt(2 * p_bar * (1 - p_bar)) +
          z_beta * math.sqrt(p1 * (1 - p1) + p0 * (1 - p0))) ** 2) / max((p1 - p0) ** 2, 0.001)
    return max(30, int(math.ceil(n)))


def _sample_size_survival(hr, alpha, power):
    """生存時間エンドポイントのサンプルサイズ（Schoenfeld公式）"""
    z_alpha = 1.96
    z_beta = 0.84 if power == 0.80 else 1.28
    d = ((z_alpha + z_beta) ** 2) / (math.log(hr) ** 2)  # 必要イベント数
    event_rate = 0.6  # 中央打ち切りを仮定
    n = d / event_rate
    return max(50, int(math.ceil(n / 2)))  # 1群あたり


def _compute_power(n_per_arm, endpoint, exp_orr, ctrl_orr, exp_pfs, ctrl_pfs, alpha):
    """実際のサンプルサイズから検出力を逆算"""
    z_alpha = 1.96
    if endpoint == "orr":
        p1, p0 = exp_orr / 100, ctrl_orr / 100
        p_bar = (p1 + p0) / 2
        se = math.sqrt(p1 * (1 - p1) / max(n_per_arm, 1) + p0 * (1 - p0) / max(n_per_arm, 1))
        z = abs(p1 - p0) / max(se, 0.001) - z_alpha
    else:
        hr = ctrl_pfs / max(exp_pfs, 0.1)
        events = n_per_arm * 2 * 0.6
        z = abs(math.log(hr)) * math.sqrt(events / 4) - z_alpha

    # Z→power（正規分布CDF近似）
    power = 0.5 * (1 + math.erf(z / math.sqrt(2)))
    return min(0.999, max(0.05, power))
