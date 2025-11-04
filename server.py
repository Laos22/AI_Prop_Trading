# server.py
from flask import Flask, request, jsonify
import joblib
import numpy as np

app = Flask(__name__)

# Завантажуємо модель .pkl (використовуємо joblib для XGBoost)
model = joblib.load('model/xgb_prop_model.pkl')
print("Модель завантажена: xgb_prop_model.pkl")

@app.route('/predict', methods=['POST'])
def predict():
    try:
        # Force парсинг JSON навіть без правильного Content-Type
        data = request.get_json(force=True)
        if not data or 'features' not in data or len(data['features']) != 7:
            return jsonify({"error": "Потрібно 7 значень в 'features'"}), 400
        
        input_data = np.array(data['features']).reshape(1, -1)
        probs = model.predict_proba(input_data)[0]
        
        # Повертаємо ймовірності: sell(0), hold(1), buy(2)
        return jsonify({
            "sell": float(probs[0]),
            "hold": float(probs[1]),
            "buy": float(probs[2])
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)  # debug=True для кращих логів помилок