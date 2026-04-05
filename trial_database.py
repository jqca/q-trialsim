"""ADC臨床試験データベース — 第一三共パイプライン+競合+Phase統計"""

# === 第一三共ADCパイプライン ===
DAIICHI_PIPELINE = [
    {"id": "enhertu", "name": "エンハーツ (T-DXd)", "target": "HER2", "dar": 8, "stage": "承認済み",
     "indication": "HER2陽性乳がん・胃がん・NSCLC",
     "trial_data": {
         "phase1": {"n": 120, "orr": 61.4, "dcr": 93.7, "pfs_months": 22.1, "dose_mg_kg": 5.4, "interval_weeks": 3},
         "phase2": {"n": 184, "orr": 60.9, "dcr": 97.3, "pfs_months": 16.4, "dose_mg_kg": 5.4, "interval_weeks": 3},
         "phase3": {"n": 524, "orr": 79.7, "dcr": 96.6, "pfs_months": 28.8, "dose_mg_kg": 5.4, "interval_weeks": 3},
     },
     "biomarkers": {"HER2_IHC": {"cutoff": "3+", "prevalence": 0.15, "orr_positive": 79.7, "orr_negative": 35.0},
                    "HER2_low": {"cutoff": "IHC1+/2+", "prevalence": 0.55, "orr_positive": 52.3, "orr_negative": 16.3}},
     "safety": {"ild_rate": 15.0, "grade3_rate": 45.0, "discontinuation_rate": 15.0},
     "revenue_億円": 7000},

    {"id": "dato_dxd", "name": "Dato-DXd (DATROWAY)", "target": "TROP2", "dar": 4, "stage": "承認申請中",
     "indication": "NSCLC・TNBC",
     "trial_data": {
         "phase1": {"n": 135, "orr": 26.0, "dcr": 75.0, "pfs_months": 6.9, "dose_mg_kg": 6.0, "interval_weeks": 3},
         "phase3": {"n": 604, "orr": 26.4, "dcr": 78.0, "pfs_months": 6.9, "dose_mg_kg": 6.0, "interval_weeks": 3},
     },
     "biomarkers": {"TROP2": {"cutoff": "H-score≥200", "prevalence": 0.60, "orr_positive": 32.0, "orr_negative": 18.0}},
     "safety": {"ocular_rate": 40.0, "stomatitis_rate": 55.0, "grade3_rate": 35.0, "discontinuation_rate": 12.0},
     "revenue_億円": 3000},

    {"id": "her3_dxd", "name": "HER3-DXd", "target": "HER3", "dar": 8, "stage": "Phase III",
     "indication": "EGFR-TKI耐性NSCLC",
     "trial_data": {
         "phase1": {"n": 57, "orr": 39.0, "dcr": 72.0, "pfs_months": 8.2, "dose_mg_kg": 5.6, "interval_weeks": 3},
         "phase2": {"n": 225, "orr": 29.8, "dcr": 69.0, "pfs_months": 5.5, "dose_mg_kg": 5.6, "interval_weeks": 3},
     },
     "biomarkers": {"HER3": {"cutoff": "IHC2+/3+", "prevalence": 0.65, "orr_positive": 39.0, "orr_negative": 15.0}},
     "safety": {"thrombocytopenia_rate": 45.0, "grade3_rate": 40.0, "ild_rate": 8.0},
     "revenue_億円": 2000},

    {"id": "i_dxd", "name": "I-DXd", "target": "B7-H3", "dar": 4, "stage": "Phase III",
     "indication": "小細胞肺がん(ES-SCLC)",
     "trial_data": {
         "phase1": {"n": 106, "orr": 52.0, "dcr": 85.0, "pfs_months": 5.8, "dose_mg_kg": 8.0, "interval_weeks": 3},
     },
     "biomarkers": {"B7H3": {"cutoff": "TPS≥1%", "prevalence": 0.80, "orr_positive": 58.0, "orr_negative": 25.0}},
     "safety": {"neutropenia_rate": 50.0, "grade3_rate": 48.0},
     "revenue_億円": 1500},

    {"id": "r_dxd", "name": "R-DXd", "target": "CDH6", "dar": 8, "stage": "Phase II",
     "indication": "卵巣がん・腎細胞がん",
     "trial_data": {
         "phase1": {"n": 68, "orr": 37.0, "dcr": 70.0, "pfs_months": 4.8, "dose_mg_kg": 4.8, "interval_weeks": 3},
     },
     "biomarkers": {"CDH6": {"cutoff": "IHC2+/3+", "prevalence": 0.45, "orr_positive": 45.0, "orr_negative": 20.0}},
     "safety": {"nausea_rate": 60.0, "grade3_rate": 30.0, "ild_rate": 10.0},
     "revenue_億円": 1000},
]

# === バイオマーカー候補一覧 ===
BIOMARKER_CANDIDATES = [
    {"id": "her2_ihc", "name": "HER2 IHC", "type": "タンパク発現", "assay_cost_万円": 0.5, "turnaround_days": 3, "prevalence_range": [0.10, 0.20], "predictive_power": 0.85},
    {"id": "her2_fish", "name": "HER2 FISH", "type": "遺伝子増幅", "assay_cost_万円": 1.5, "turnaround_days": 5, "prevalence_range": [0.12, 0.18], "predictive_power": 0.90},
    {"id": "trop2", "name": "TROP2 IHC", "type": "タンパク発現", "assay_cost_万円": 0.5, "turnaround_days": 3, "prevalence_range": [0.50, 0.70], "predictive_power": 0.65},
    {"id": "pdl1_tps", "name": "PD-L1 TPS", "type": "免疫チェックポイント", "assay_cost_万円": 0.8, "turnaround_days": 4, "prevalence_range": [0.20, 0.40], "predictive_power": 0.55},
    {"id": "pdl1_cps", "name": "PD-L1 CPS", "type": "免疫チェックポイント", "assay_cost_万円": 0.8, "turnaround_days": 4, "prevalence_range": [0.30, 0.50], "predictive_power": 0.60},
    {"id": "tmb", "name": "TMB (腫瘍変異量)", "type": "ゲノム", "assay_cost_万円": 5.0, "turnaround_days": 14, "prevalence_range": [0.15, 0.25], "predictive_power": 0.50},
    {"id": "msi", "name": "MSI (マイクロサテライト不安定性)", "type": "ゲノム", "assay_cost_万円": 1.0, "turnaround_days": 5, "prevalence_range": [0.05, 0.15], "predictive_power": 0.70},
    {"id": "ctdna", "name": "ctDNA", "type": "リキッドバイオプシー", "assay_cost_万円": 8.0, "turnaround_days": 10, "prevalence_range": [0.60, 0.80], "predictive_power": 0.45},
    {"id": "ki67", "name": "Ki-67 (増殖マーカー)", "type": "タンパク発現", "assay_cost_万円": 0.3, "turnaround_days": 2, "prevalence_range": [0.40, 0.60], "predictive_power": 0.40},
    {"id": "cd8_til", "name": "CD8+ TIL (腫瘍浸潤リンパ球)", "type": "免疫", "assay_cost_万円": 1.2, "turnaround_days": 5, "prevalence_range": [0.25, 0.45], "predictive_power": 0.55},
]

# === 臨床試験Phase統計 ===
PHASE_STATISTICS = {
    "phase1": {"name": "Phase I", "duration_months": 18, "cost_億円": 15, "base_success_rate": 0.72, "typical_n": [30, 120], "primary_endpoint": "安全性・MTD"},
    "phase2": {"name": "Phase II", "duration_months": 30, "cost_億円": 50, "base_success_rate": 0.45, "typical_n": [100, 300], "primary_endpoint": "ORR/DCR"},
    "phase3": {"name": "Phase III", "duration_months": 36, "cost_億円": 200, "base_success_rate": 0.62, "typical_n": [300, 800], "primary_endpoint": "PFS/OS"},
    "approval": {"name": "承認申請", "duration_months": 18, "cost_億円": 30, "base_success_rate": 0.90, "typical_n": [0, 0], "primary_endpoint": "—"},
}

# === エンドポイント定義 ===
ENDPOINTS = [
    {"id": "orr", "name": "ORR (奏効率)", "type": "二値", "phase": ["phase2", "phase3"], "typical_threshold": 30.0, "analysis": "Fisher正確検定/χ²検定"},
    {"id": "dcr", "name": "DCR (病勢制御率)", "type": "二値", "phase": ["phase2"], "typical_threshold": 60.0, "analysis": "Fisher正確検定"},
    {"id": "pfs", "name": "PFS (無増悪生存期間)", "type": "生存時間", "phase": ["phase3"], "typical_threshold": 6.0, "analysis": "Log-rank検定"},
    {"id": "os", "name": "OS (全生存期間)", "type": "生存時間", "phase": ["phase3"], "typical_threshold": 12.0, "analysis": "Log-rank検定"},
    {"id": "dor", "name": "DoR (奏効期間)", "type": "生存時間", "phase": ["phase2", "phase3"], "typical_threshold": 8.0, "analysis": "Kaplan-Meier"},
]


def get_pipeline():
    return DAIICHI_PIPELINE

def get_pipeline_by_id(adc_id):
    for p in DAIICHI_PIPELINE:
        if p["id"] == adc_id:
            return p
    return None

def get_biomarkers():
    return BIOMARKER_CANDIDATES

def get_phase_stats():
    return PHASE_STATISTICS

def get_endpoints():
    return ENDPOINTS
