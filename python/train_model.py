# train_model.py
import pandas as pd
import numpy as np
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
import pandas_ta as ta
from skl2onnx import to_onnx
import os

print("=== ПОЧИНАЄМО НАВЧАННЯ ===")

csv_path = 'data/EURUSD_M5.csv'  # ← ОНОВЛЕНО
if not os.path.exists(csv_path):
    print(f"ПОМИЛКА: Файл {csv_path} не знайдено!")
    print("Експортуй з MT5 → History Center → EURUSD M5 → Export → збережи в папку data/")
    exit()

df = pd.read_csv(csv_path, sep='\t')
print(f"Завантажено {len(df)} рядків")

# Фічі
df['rsi'] = ta.rsi(df['Close'], length=14)
macd = ta.macd(df['Close'])
df['macd'] = macd['MACD_12_26_9']
df['macd_signal'] = macd['MACDs_12_26_9']
stoch = ta.stoch(df['High'], df['Low'], df['Close'])
df['stoch_k'] = stoch['STOCHk_14_3_3']
df['stoch_d'] = stoch['STOCHd_14_3_3']
df['atr'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)
df['datetime'] = pd.to_datetime(df['Date'] + ' ' + df['Time'], errors='coerce')
df['hour'] = df['datetime'].dt.hour

# --- ТАРГЕТ ---
future_return = df['Close'].shift(-1) - df['Close']
threshold = df['Close'].diff().abs().rolling(100).mean().iloc[-1] * 1.5
df['target'] = np.where(future_return > threshold, 1,
               np.where(future_return < -threshold, -1, 0))

df['target'] = df['target'].map({-1: 0, 0: 1, 1: 2})  # ← ВИПРАВЛЕНО

df = df.dropna()
features = ['rsi', 'macd', 'macd_signal', 'stoch_k', 'stoch_d', 'atr', 'hour']
X = df[features]
y = df['target']

print(f"Даних: {len(X)} | Sell: {(y==0).sum()} | Hold: {(y==1).sum()} | Buy: {(y==2).sum()}")

# Навчання
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, shuffle=False)
model = XGBClassifier(n_estimators=200, max_depth=6, learning_rate=0.05, random_state=42)
model.fit(X_train, y_train)

preds = model.predict(X_test)
print(f"Точність: {accuracy_score(y_test, preds):.3f}")

# --- ЕКСПОРТ ---
os.makedirs("model", exist_ok=True)

try:
    import xgboost as xgb
    import numpy as np
    from onnxmltools import convert_xgboost
    from onnxmltools.convert.common.data_types import FloatTensorType
    from onnxmltools.utils import save_model

    # Завантажуємо як Booster (не як XGBClassifier)
    booster = xgb.Booster()
    booster.load_model("model/xgb_prop_model.model")

    # ДОДАЄМО feature_names ВРУЧНУ
    booster.feature_names = [f"f{i}" for i in range(7)]  # f0, f1, ..., f6

    # Описуємо вхід
    initial_type = [('float_input', FloatTensorType([None, 7]))]

    # Конвертуємо
    onnx_model = convert_xgboost(booster, initial_types=initial_type, target_opset=12)

    # Зберігаємо
    onnx_path = "model/xgb_prop_model.onnx"
    save_model(onnx_model, onnx_path)

    print(f"МОДЕЛЬ УСПІШНО ЗБЕРЕЖЕНА: {onnx_path}")

except Exception as e:
    print(f"ПОМИЛКА ЕКСПОРТУ: {e}")