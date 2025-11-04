# save_model_pkl.py — конвертує .model → .pkl
import pickle
import xgboost as xgb
import os

print("=== КОНВЕРТАЦІЯ .model → .pkl ===")

model_path = "model/xgb_prop_model.model"
pkl_path = "model/xgb_prop_model.pkl"

if not os.path.exists(model_path):
    print(f"ПОМИЛКА: Файл {model_path} не знайдено!")
    exit(1)

# Завантажуємо Booster
booster = xgb.Booster()
booster.load_model(model_path)

# Конвертуємо в XGBClassifier
from xgboost import XGBClassifier
model = XGBClassifier()
model._Booster = booster
model.n_classes_ = 3
model.classes_ = [0, 1, 2]

# Зберігаємо .pkl
with open(pkl_path, 'wb') as f:
    pickle.dump(model, f)

print(f"УСПІШНО ЗБЕРЕЖЕНО: {pkl_path}")
print("Готово до запуску Flask!")
