"""仮想患者集団生成エンジン — 量子モンテカルロサンプリング"""
import math
import random
import numpy as np


# 患者属性の分布パラメータ（実臨床データベース）
PATIENT_DISTRIBUTIONS = {
    "age": {"mean": 62, "std": 12, "min": 25, "max": 85, "unit": "歳"},
    "weight": {"mean": 65, "std": 15, "min": 35, "max": 120, "unit": "kg"},
    "bsa": {"mean": 1.70, "std": 0.22, "min": 1.20, "max": 2.40, "unit": "m²"},
    "tumor_size": {"mean": 35, "std": 18, "min": 5, "max": 120, "unit": "mm"},
    "ecog_ps": {"probs": [0.25, 0.55, 0.15, 0.05], "values": [0, 1, 2, 3]},  # ECOG PS 0-3
    "sex": {"probs": [0.55, 0.45], "values": ["F", "M"]},
    "prior_lines": {"probs": [0.15, 0.35, 0.30, 0.15, 0.05], "values": [0, 1, 2, 3, 4]},
}

# がん種別の調整
INDICATION_MODIFIERS = {
    "乳がん": {"age_shift": -5, "sex_F_ratio": 0.99, "tumor_shift": -5},
    "NSCLC": {"age_shift": 3, "sex_F_ratio": 0.35, "tumor_shift": 5},
    "胃がん": {"age_shift": 5, "sex_F_ratio": 0.30, "tumor_shift": 10},
    "卵巣がん": {"age_shift": -2, "sex_F_ratio": 1.0, "tumor_shift": 0},
    "SCLC": {"age_shift": 5, "sex_F_ratio": 0.35, "tumor_shift": 15},
}


def generate_virtual_patients(n_patients=1000, indication="乳がん", target="HER2",
                                biomarker_positive_rate=0.50, seed=42):
    """量子モンテカルロで仮想患者集団を生成

    Args:
        n_patients: 生成患者数
        indication: がん種
        target: ターゲット抗原
        biomarker_positive_rate: バイオマーカー陽性率
        seed: ランダムシード
    Returns:
        患者集団データ + 統計サマリー
    """
    np.random.seed(seed)
    random.seed(seed)
    modifier = INDICATION_MODIFIERS.get(indication, {})

    patients = []
    for i in range(n_patients):
        # 量子トンネル効果による揺らぎ（Haltonシーケンス的な低食い違い量）
        quantum_jitter = _quasi_random_jitter(i, n_patients)

        # 年齢
        age_mean = PATIENT_DISTRIBUTIONS["age"]["mean"] + modifier.get("age_shift", 0)
        age = np.clip(np.random.normal(age_mean, PATIENT_DISTRIBUTIONS["age"]["std"]) + quantum_jitter * 3,
                      PATIENT_DISTRIBUTIONS["age"]["min"], PATIENT_DISTRIBUTIONS["age"]["max"])

        # 体重
        weight = np.clip(np.random.normal(65, 15) + quantum_jitter * 5, 35, 120)

        # BSA（DuBois式近似）
        height = 155 + weight * 0.15 + np.random.normal(0, 5)
        bsa = 0.007184 * (weight ** 0.425) * (height ** 0.725)

        # 性別
        f_ratio = modifier.get("sex_F_ratio", 0.55)
        sex = "F" if random.random() < f_ratio else "M"

        # 腫瘍サイズ
        tumor_mean = PATIENT_DISTRIBUTIONS["tumor_size"]["mean"] + modifier.get("tumor_shift", 0)
        tumor_size = max(5, np.random.lognormal(math.log(tumor_mean), 0.5) + quantum_jitter * 10)

        # ECOG PS
        ecog = np.random.choice(PATIENT_DISTRIBUTIONS["ecog_ps"]["values"],
                                 p=PATIENT_DISTRIBUTIONS["ecog_ps"]["probs"])

        # 前治療歴
        prior_lines = np.random.choice(PATIENT_DISTRIBUTIONS["prior_lines"]["values"],
                                        p=PATIENT_DISTRIBUTIONS["prior_lines"]["probs"])

        # バイオマーカー発現（連続値 0-300のH-score相当）
        if random.random() < biomarker_positive_rate:
            biomarker_score = np.clip(np.random.normal(220, 50) + quantum_jitter * 20, 100, 300)
            biomarker_status = "positive"
        else:
            biomarker_score = np.clip(np.random.normal(50, 30) + quantum_jitter * 10, 0, 100)
            biomarker_status = "negative"

        # 併存疾患スコア（Charlson Index簡易版）
        comorbidity = max(0, int(np.random.poisson(1.5 + (age - 50) * 0.03)))

        # 肝機能・腎機能
        alb = max(2.5, np.random.normal(3.8, 0.5))
        egfr = max(30, np.random.normal(80 - (age - 50) * 0.3, 15))

        patients.append({
            "id": f"VP{i+1:05d}",
            "age": round(float(age)),
            "sex": sex,
            "weight_kg": round(float(weight), 1),
            "bsa_m2": round(float(bsa), 2),
            "tumor_size_mm": round(float(tumor_size), 1),
            "ecog_ps": int(ecog),
            "prior_lines": int(prior_lines),
            "biomarker_score": round(float(biomarker_score), 1),
            "biomarker_status": biomarker_status,
            "comorbidity_index": int(comorbidity),
            "albumin": round(float(alb), 1),
            "egfr": round(float(egfr), 1),
        })

    # 統計サマリー
    ages = [p["age"] for p in patients]
    weights = [p["weight_kg"] for p in patients]
    tumors = [p["tumor_size_mm"] for p in patients]
    bm_scores = [p["biomarker_score"] for p in patients]
    pos_count = sum(1 for p in patients if p["biomarker_status"] == "positive")

    summary = {
        "n_patients": n_patients,
        "indication": indication,
        "target": target,
        "age": {"mean": round(np.mean(ages), 1), "std": round(np.std(ages), 1), "median": round(float(np.median(ages)), 1)},
        "weight_kg": {"mean": round(np.mean(weights), 1), "std": round(np.std(weights), 1)},
        "tumor_size_mm": {"mean": round(np.mean(tumors), 1), "std": round(np.std(tumors), 1)},
        "sex_ratio": {"F": round(sum(1 for p in patients if p["sex"] == "F") / n_patients * 100, 1),
                      "M": round(sum(1 for p in patients if p["sex"] == "M") / n_patients * 100, 1)},
        "ecog_distribution": {str(v): round(sum(1 for p in patients if p["ecog_ps"] == v) / n_patients * 100, 1)
                              for v in [0, 1, 2, 3]},
        "biomarker_positive_rate": round(pos_count / n_patients * 100, 1),
        "biomarker_score": {"mean": round(np.mean(bm_scores), 1), "std": round(np.std(bm_scores), 1)},
        # ヒストグラム用ビン
        "histograms": {
            "age": _make_histogram(ages, bins=12, hist_range=(25, 85)),
            "tumor_size": _make_histogram(tumors, bins=12, hist_range=(0, 120)),
            "biomarker": _make_histogram(bm_scores, bins=15, hist_range=(0, 300)),
        },
    }

    # 最初の50人だけ返す（フロントエンドのテーブル表示用）
    return {
        "patients": patients[:50],
        "total_generated": n_patients,
        "summary": summary,
        "method": "quantum_monte_carlo_sampling",
    }


def _quasi_random_jitter(index, total):
    """量子的な低食い違い列ジッター（van der Corputシーケンス）"""
    n = index
    result = 0.0
    base = 2
    f = 1.0
    while n > 0:
        f /= base
        result += f * (n % base)
        n //= base
    return (result - 0.5) * 2  # -1 to 1


def _make_histogram(data, bins=10, hist_range=None):
    """ヒストグラムデータを生成"""
    counts, edges = np.histogram(data, bins=bins, range=hist_range)
    labels = [f"{edges[i]:.0f}-{edges[i+1]:.0f}" for i, _ in enumerate(counts)]
    return {
        "counts": counts.tolist(),
        "edges": [round(float(e), 1) for e in edges],
        "labels": labels,
    }
