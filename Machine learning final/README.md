# Egypt Property Price Estimator

Machine-learning app that estimates the **asking price** (for sale) or the **monthly rent** of a property in Egypt
from its location, specifications and amenities. Two independent models (sale / rent) trained on ~245K cleaned listings.

## How it was built
1. **Cleaning** – unified categories, parsed prices / coordinates / dates, removed duplicates and price-per-m² outliers, normalised amenities.
2. **EDA** – price distributions, location effect, amenity uplift.
3. **Preprocessing** – one-hot (low-cardinality), target encoding (compound / area / district), 18 amenity flags; target = `log1p(price)`.
4. **Modeling** – Ridge, Random Forest, ExtraTrees, HistGradientBoosting, XGBoost, LightGBM, CatBoost → Optuna tuning of the best three → final choice on a 20 % hold-out set.
5. **App** – Streamlit interface returning the estimate, a likely range (80 %), price per m² and a comparison with the compound median.

## Results (hold-out set)
| | R² (log price) | MAPE | Within ±20 % |
|---|---|---|---|
| For sale | _fill in_ | _fill in_ | _fill in_ |
| For rent | _fill in_ | _fill in_ | _fill in_ |

## Project structure
```
main.py                 Streamlit interface
predictor.py            loading the models + producing estimates (no Streamlit dependency)
model_buy.joblib        trained pipeline — sale
model_rent.joblib       trained pipeline — rent
app_metadata.json       dropdown options, model metrics, error band
requirements.txt
.streamlit/config.toml  theme
```

## Run locally
```bash
pip install -r requirements.txt
streamlit run main.py
```

## Notes
- The raw dataset (~100 MB) is not included (see `.gitignore`).
- Library versions in `requirements.txt` must match the ones used for training, otherwise the model files may fail to load.
- Estimates are statistical and based on asking prices, not final transaction prices.
