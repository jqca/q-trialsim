"""Q-TrialSim — 量子臨床試験デジタルツインプラットフォーム"""
from flask import Flask, request, jsonify
import json, os, traceback

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024
ANTHROPIC_API_KEY = os.environ.get('ANTHROPIC_API_KEY', '')


@app.route('/')
def index():
    html_path = os.path.join(os.path.dirname(__file__), 'templates', 'index.html')
    with open(html_path, 'r', encoding='utf-8') as f:
        return f.read()


# === パイプラインAPI ===

@app.route('/api/pipeline')
def api_pipeline():
    from trial_database import get_pipeline
    return jsonify({"pipeline": get_pipeline()})


@app.route('/api/components')
def api_components():
    from trial_database import get_biomarkers, get_phase_stats, get_endpoints, DAIICHI_PIPELINE
    return jsonify({
        "biomarkers": get_biomarkers(),
        "phase_stats": get_phase_stats(),
        "endpoints": get_endpoints(),
        "targets": list(set(p["target"] for p in DAIICHI_PIPELINE)),
        "indications": ["乳がん", "NSCLC", "胃がん", "卵巣がん", "SCLC"],
    })


# === 仮想患者生成API ===

@app.route('/api/generate-patients', methods=['POST'])
def api_generate_patients():
    try:
        from virtual_patient import generate_virtual_patients
        data = request.get_json() or {}
        result = generate_virtual_patients(
            n_patients=min(int(data.get('n_patients', 1000)), 10000),
            indication=data.get('indication', '乳がん'),
            target=data.get('target', 'HER2'),
            biomarker_positive_rate=float(data.get('biomarker_positive_rate', 0.50)),
            seed=int(data.get('seed', 42)),
        )
        return jsonify({"status": "ok", **result})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


# === 投与量最適化API ===

@app.route('/api/optimize-dose', methods=['POST'])
def api_optimize_dose():
    try:
        from dose_optimizer import optimize_dose_schedule
        data = request.get_json() or {}
        result = optimize_dose_schedule(
            target=data.get('target', 'HER2'),
            dar=int(data.get('dar', 8)),
            payload_potency=float(data.get('potency', 0.95)),
        )
        return jsonify({"status": "ok", **result})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


# === バイオマーカー選択API ===

@app.route('/api/select-biomarkers', methods=['POST'])
def api_select_biomarkers():
    try:
        from biomarker_selector import select_optimal_biomarkers
        data = request.get_json() or {}
        result = select_optimal_biomarkers(
            target=data.get('target', 'HER2'),
            n_markers_max=int(data.get('n_markers_max', 3)),
        )
        return jsonify({"status": "ok", **result})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


# === 試験デザイン最適化API ===

@app.route('/api/optimize-design', methods=['POST'])
def api_optimize_design():
    try:
        from trial_designer import optimize_trial_design
        data = request.get_json() or {}
        result = optimize_trial_design(
            target=data.get('target', 'HER2'),
            phase=data.get('phase', 'phase3'),
            expected_orr=float(data.get('expected_orr', 50)),
            control_orr=float(data.get('control_orr', 25)),
            expected_pfs=float(data.get('expected_pfs', 12)),
            control_pfs=float(data.get('control_pfs', 6)),
        )
        return jsonify({"status": "ok", **result})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


# === コスト・確率シミュレーションAPI ===

@app.route('/api/simulate-economics', methods=['POST'])
def api_simulate_economics():
    try:
        from trial_designer import simulate_phase_economics
        data = request.get_json() or {}
        result = simulate_phase_economics(
            target=data.get('target', 'HER2'),
            dar=int(data.get('dar', 8)),
            safety_score=float(data.get('safety_score', 70)),
            potency_score=float(data.get('potency_score', 80)),
        )
        return jsonify({"status": "ok", **result})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


# === AIトライアルアドバイザーAPI ===

@app.route('/api/ai-advisor', methods=['POST'])
def api_ai_advisor():
    try:
        data = request.get_json() or {}
        message = data.get('message', '')
        history = data.get('history', [])

        if not ANTHROPIC_API_KEY:
            return jsonify({"status": "ok", "response": "ANTHROPIC_API_KEYが設定されていません。"})

        import requests as req
        system_prompt = """あなたはADC（抗体薬物複合体）の臨床試験設計に特化した量子創薬AIアドバイザーです。
第一三共のDXdプラットフォーム（エンハーツ、Dato-DXd、HER3-DXd、I-DXd、R-DXd）の臨床試験データに精通しています。

専門領域:
- 臨床試験デザイン（Phase I-III、ランダム化、エンドポイント選択）
- 統計解析（検出力、サンプルサイズ、中間解析、α消費関数）
- バイオマーカー戦略（患者層別化、コンパニオン診断）
- PK/PDモデリングと用量選択
- ADCの臨床開発における特有の課題（ILD管理、用量調整）
- 規制戦略（FDA/PMDA Breakthrough Therapy、加速承認）
- 開発コスト最適化とNPV計算

日本語で簡潔に回答してください。具体的なデータや数値を交えてください。"""

        messages = []
        for h in history[-6:]:
            messages.append({"role": h["role"], "content": h["content"]})
        messages.append({"role": "user", "content": message})

        resp = req.post('https://api.anthropic.com/v1/messages',
            headers={'x-api-key': ANTHROPIC_API_KEY, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'},
            json={'model': 'claude-haiku-4-5-20251001', 'max_tokens': 600, 'system': system_prompt, 'messages': messages},
            timeout=20)

        if resp.status_code == 200:
            ai_response = resp.json()['content'][0]['text']
        else:
            ai_response = f"APIエラー（{resp.status_code}）"

        return jsonify({"status": "ok", "response": ai_response})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/health')
def api_health():
    return jsonify({"status": "ok", "app": "Q-TrialSim", "version": "1.0.0", "anthropic_api": bool(ANTHROPIC_API_KEY)})


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5003))
    app.run(host='0.0.0.0', port=port, debug=True)
