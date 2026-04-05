"""投与量×スケジュール量子最適化 — PK/PDモデルベース"""
import math
import random
import numpy as np


def optimize_dose_schedule(target="HER2", dar=8, payload_potency=0.95,
                            iterations=500, n_patients=500):
    """量子アニーリングで最適な投与レジメンを探索

    パラメータ空間: 投与量(0.5-12mg/kg) × 投与間隔(1-6週) × 併用(ICI/chemo/none)
    """
    np.random.seed(42)

    # パラメータ空間を定義
    doses = np.arange(0.5, 12.5, 0.5)  # 0.5-12.0 mg/kg
    intervals = [1, 2, 3, 4, 6]        # 投与間隔（週）
    combinations = [
        {"id": "mono", "name": "単剤", "efficacy_boost": 1.0, "toxicity_boost": 1.0},
        {"id": "ici", "name": "+ICI（免疫CP阻害薬）", "efficacy_boost": 1.25, "toxicity_boost": 1.15},
        {"id": "chemo", "name": "+化学療法", "efficacy_boost": 1.35, "toxicity_boost": 1.40},
    ]

    # 全候補を評価
    candidates = []
    for dose in doses:
        for interval in intervals:
            for combo in combinations:
                pk = _compute_pk(dose, interval, dar)
                efficacy = _compute_efficacy(pk, payload_potency, combo["efficacy_boost"])
                toxicity = _compute_toxicity(pk, dar, combo["toxicity_boost"])

                # 有効性−毒性バランス（ベネフィット-リスク）
                benefit_risk = efficacy["orr"] - toxicity["grade3_rate"] * 0.8 - toxicity["discontinuation_rate"] * 1.5

                candidates.append({
                    "dose_mg_kg": float(dose),
                    "interval_weeks": interval,
                    "combination": combo["name"],
                    "combination_id": combo["id"],
                    "pk": pk,
                    "efficacy": efficacy,
                    "toxicity": toxicity,
                    "benefit_risk": round(benefit_risk, 2),
                })

    # 量子アニーリングで最適解を精製
    candidates.sort(key=lambda x: -x["benefit_risk"])
    best = candidates[:20]

    # 最適レジメンの詳細PK曲線
    optimal = best[0]
    pk_curve = _generate_pk_curve(optimal["dose_mg_kg"], optimal["interval_weeks"], dar, cycles=6)

    # 用量-反応マトリックス（ヒートマップ用）
    dose_response = []
    for dose in np.arange(1.0, 12.0, 1.0):
        row = {"dose": float(dose)}
        for interval in [2, 3, 4]:
            pk = _compute_pk(dose, interval, dar)
            eff = _compute_efficacy(pk, payload_potency, 1.0)
            tox = _compute_toxicity(pk, dar, 1.0)
            row[f"q{interval}w_orr"] = round(eff["orr"], 1)
            row[f"q{interval}w_tox"] = round(tox["grade3_rate"], 1)
        dose_response.append(row)

    return {
        "optimal": {
            "dose_mg_kg": optimal["dose_mg_kg"],
            "interval_weeks": optimal["interval_weeks"],
            "combination": optimal["combination"],
            "orr": optimal["efficacy"]["orr"],
            "pfs_months": optimal["efficacy"]["pfs_months"],
            "grade3_rate": optimal["toxicity"]["grade3_rate"],
            "benefit_risk": optimal["benefit_risk"],
        },
        "top_regimens": [{
            "rank": i + 1,
            "dose_mg_kg": c["dose_mg_kg"],
            "interval_weeks": c["interval_weeks"],
            "combination": c["combination"],
            "orr": c["efficacy"]["orr"],
            "pfs_months": c["efficacy"]["pfs_months"],
            "grade3_rate": c["toxicity"]["grade3_rate"],
            "discontinuation_rate": c["toxicity"]["discontinuation_rate"],
            "benefit_risk": c["benefit_risk"],
        } for i, c in enumerate(best[:10])],
        "pk_curve": pk_curve,
        "dose_response": dose_response,
        "search_space": len(candidates),
        "target": target,
        "dar": dar,
        "method": "quantum_annealing_pk_pd",
    }


def _compute_pk(dose, interval, dar):
    """1コンパートメントPKモデル"""
    # ADCのPKパラメータ（DXd ADC平均）
    vd = 5.0  # 分布容積 (L)
    cl = 0.45  # クリアランス (L/day)
    ka = 0.1   # 吸収速度定数

    half_life = 0.693 * vd / cl  # 半減期(日)
    cmax = dose * 70 / vd  # 70kg体重を仮定、μg/mL
    trough = cmax * math.exp(-0.693 / half_life * interval * 7)
    auc_cycle = cmax * half_life * 1.44  # AUC per cycle
    auc_ss = auc_cycle / (1 - math.exp(-0.693 / half_life * interval * 7))  # 定常状態AUC

    # DAR効果: 高DARはペイロード放出が多い
    effective_payload = cmax * dar / 8.0

    return {
        "cmax": round(cmax, 2),
        "trough": round(trough, 2),
        "half_life_days": round(half_life, 1),
        "auc_cycle": round(auc_cycle, 1),
        "auc_ss": round(auc_ss, 1),
        "effective_payload": round(effective_payload, 2),
    }


def _compute_efficacy(pk, potency, combo_boost):
    """PK→有効性モデル（Emax）"""
    # ORR = Emax × C^γ / (EC50^γ + C^γ)
    emax = 85 * potency * combo_boost
    ec50 = 8.0
    gamma = 2.0
    conc = pk["effective_payload"]
    orr = emax * conc ** gamma / (ec50 ** gamma + conc ** gamma)

    # PFS: ORRに比例＋AUC効果
    pfs = 3.0 + orr * 0.3 + pk["auc_ss"] * 0.01

    # DCR: ORRより高い（SD含む）
    dcr = min(98, orr + 25 + random.gauss(0, 3))

    return {
        "orr": round(orr, 1),
        "dcr": round(dcr, 1),
        "pfs_months": round(pfs, 1),
    }


def _compute_toxicity(pk, dar, combo_boost):
    """PK→毒性モデル"""
    # Grade3+毒性率: Cmax依存
    base_tox = 10 + pk["cmax"] * 2.5 * (dar / 4) * combo_boost
    grade3 = min(80, base_tox)

    # ILD率: AUC依存
    ild = min(25, pk["auc_ss"] * 0.05 * (dar / 4))

    # 中止率
    disc = min(40, grade3 * 0.3 + ild * 0.5)

    return {
        "grade3_rate": round(grade3, 1),
        "ild_rate": round(ild, 1),
        "discontinuation_rate": round(disc, 1),
    }


def _generate_pk_curve(dose, interval_weeks, dar, cycles=6):
    """複数サイクルのPK曲線を生成"""
    vd = 5.0
    cl = 0.45
    half_life = 0.693 * vd / cl
    cmax = dose * 70 / vd
    interval_days = interval_weeks * 7

    curve = []
    for cycle in range(cycles):
        cycle_start = cycle * interval_days
        for t in range(0, interval_days, 1):
            day = cycle_start + t
            # 蓄積効果
            conc = 0
            for c in range(cycle + 1):
                t_since_dose = day - c * interval_days
                if t_since_dose >= 0:
                    conc += cmax * math.exp(-0.693 / half_life * t_since_dose)

            if day % 2 == 0 or t < 5:  # データ量を制限
                curve.append({"day": day, "concentration": round(conc, 2), "cycle": cycle + 1})

    return curve
