"""Prediction engine for the Egypt Property Price Estimator.

This module has no Streamlit dependency, so it can be unit-tested on its own.
It loads two trained scikit-learn pipelines (sale / rent) plus a small JSON file
with the dropdown options and model metrics, and turns user input into an estimate.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence

import joblib
import numpy as np
import pandas as pd

REQUIRED_FILES = ("app_metadata.json", "model_buy.joblib", "model_rent.joblib")
CATEGORY_LABELS = {"buy": "For sale", "rent": "For rent"}
OTHER_COMPOUND = "Other (not in list)"


class ArtifactError(RuntimeError):
    """Raised when the model / metadata files are missing or cannot be loaded."""

    def __init__(self, message: str, missing: Sequence[str] = ()):
        super().__init__(message)
        self.missing = tuple(missing)


@dataclass(frozen=True)
class PropertyInput:
    category: str                 # "buy" | "rent"
    city: str
    area: str
    compound: str                 # a compound name or OTHER_COMPOUND
    property_type: str
    completion_status: str
    furnished: str
    payment_method: str
    area_m2: float
    bedrooms: int
    bathrooms: int
    amenities: tuple = ()


@dataclass(frozen=True)
class Estimate:
    price: float
    low: float
    high: float
    price_per_m2: float
    market_price_per_m2: Optional[float]   # median EGP/m2 of the chosen compound (if known)
    known_compound: bool
    typical_error_pct: Optional[float]
    within_20_pct: Optional[float]


def round_sig(x: float, digits: int = 3) -> float:
    """Round to a number of significant digits (12,493,217 -> 12,500,000)."""
    if x == 0 or not math.isfinite(x):
        return x
    return round(x, -int(math.floor(math.log10(abs(x)))) + (digits - 1))


def format_compact(x: float) -> str:
    """12,493,200 -> '12.49 M' | 85,400 -> '85,400'"""
    if x >= 1e6:
        return f"{x / 1e6:,.2f} M"
    return f"{x:,.0f}"


class PricePredictor:
    def __init__(self, base_dir: str | Path):
        base = Path(base_dir)
        missing = [name for name in REQUIRED_FILES if not (base / name).is_file()]
        if missing:
            raise ArtifactError(f"Missing file(s) in {base}: {', '.join(missing)}", missing)

        try:
            with open(base / "app_metadata.json", encoding="utf-8") as fh:
                self.meta = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            raise ArtifactError(f"app_metadata.json could not be read: {exc}") from exc

        self.models = {}
        for cat in ("buy", "rent"):
            path = base / f"model_{cat}.joblib"
            try:
                self.models[cat] = joblib.load(path)
            except Exception as exc:  # version mismatch, corrupted file, missing optional library ...
                raise ArtifactError(
                    f"{path.name} could not be loaded ({type(exc).__name__}: {exc}). "
                    "This usually means the installed scikit-learn / lightgbm / xgboost versions differ "
                    "from the ones used for training — install the versions pinned in requirements.txt."
                ) from exc

        try:
            self._locations = pd.DataFrame(self.meta["locations"])
            self._feature_columns = list(self.meta["feature_columns"])
            self._amenity_columns = dict(self.meta["amenity_columns"])
            self._error_band = self.meta["error_band_log"]
            self._options = self.meta["options"]
            self._ranges = self.meta["ranges"]
        except KeyError as exc:
            raise ArtifactError(f"app_metadata.json is missing the key {exc}") from exc

        for cat in ("buy", "rent"):
            col = f"n_{cat}"
            if col not in self._locations:
                self._locations[col] = 1
        self._area_coords = self._locations.groupby(["city", "area"])[["lat", "lon"]].median()

    # ------------------------------------------------------------ options for the UI
    def categories(self) -> list:
        return [c for c in ("buy", "rent") if c in self.models]

    def cities(self, cat: str) -> list:
        d = self._locations[self._locations[f"n_{cat}"] > 0]
        return sorted(d["city"].unique())

    def areas(self, cat: str, city: str) -> list:
        d = self._locations[(self._locations["city"] == city) & (self._locations[f"n_{cat}"] > 0)]
        return sorted(d["area"].unique())

    def compounds(self, cat: str, city: str, area: str) -> list:
        d = self._locations[(self._locations["city"] == city) & (self._locations["area"] == area)
                            & (self._locations[f"n_{cat}"] > 0)]
        return d.sort_values(f"n_{cat}", ascending=False)["compound"].tolist()

    def options(self, cat: str, key: str) -> list:
        return list(self._options[cat][key])

    @property
    def amenity_names(self) -> list:
        return list(self._amenity_columns)

    def limits(self, cat: str) -> dict:
        return {k: (float(v[0]), float(v[1])) for k, v in self._ranges[cat].items()}

    def quality(self, cat: str) -> dict:
        m = self.meta.get("metrics", {}).get(cat, {})
        return {"model": self.meta.get("winner", {}).get(cat), "r2": m.get("R2_log"),
                "mape": m.get("MAPE_pct"), "within20": m.get("Within20_pct")}

    @property
    def n_listings(self) -> Optional[int]:
        return self.meta.get("dataset", {}).get("rows_after_cleaning")

    # ------------------------------------------------------------ prediction
    def _compound_row(self, compound: str):
        r = self._locations[self._locations["compound"] == compound]
        return None if r.empty else r.iloc[0]

    def build_features(self, inp: PropertyInput) -> pd.DataFrame:
        known = None if inp.compound == OTHER_COMPOUND else self._compound_row(inp.compound)
        if known is not None:
            compound, area, district, lat, lon = known["compound"], known["area"], known["district"], known["lat"], known["lon"]
        else:  # unseen compound -> fall back to the typical location of the chosen area
            sub = self._locations[(self._locations["city"] == inp.city) & (self._locations["area"] == inp.area)]
            district = sub["district"].mode().iat[0] if len(sub) else "unknown"
            key = (inp.city, inp.area)
            lat, lon = self._area_coords.loc[key] if key in self._area_coords.index else (np.nan, np.nan)
            compound, area = "unknown", inp.area
        row = {
            "area_value": float(inp.area_m2), "bedrooms": int(inp.bedrooms), "bathrooms": int(inp.bathrooms),
            "lat_c": lat, "lon_c": lon, "amenities_count": len(inp.amenities),
            "property_type": inp.property_type, "completion_status": inp.completion_status,
            "furnished": inp.furnished, "payment_method": inp.payment_method, "city": inp.city,
            "compound": compound, "area": area, "district": district,
        }
        for name, column in self._amenity_columns.items():
            row[column] = int(name in inp.amenities)
        return pd.DataFrame([row])[self._feature_columns]

    def predict(self, inp: PropertyInput) -> Estimate:
        if inp.category not in self.models:
            raise ValueError(f"No model available for '{inp.category}'.")
        if inp.area_m2 <= 0:
            raise ValueError("Area must be greater than zero.")

        features = self.build_features(inp)
        price = float(np.expm1(self.models[inp.category].predict(features)[0]))
        if not math.isfinite(price) or price <= 0:
            raise ValueError("The model returned an invalid value for this combination of inputs.")

        low_q, high_q = self._error_band[inp.category]
        known = None if inp.compound == OTHER_COMPOUND else self._compound_row(inp.compound)
        market = None
        if known is not None:
            value = known.get(f"ppsm_{inp.category}")
            market = float(value) if value is not None and not pd.isna(value) else None
        q = self.quality(inp.category)
        return Estimate(
            price=round_sig(price), low=round_sig(price * math.exp(low_q)), high=round_sig(price * math.exp(high_q)),
            price_per_m2=round_sig(price / inp.area_m2), market_price_per_m2=market,
            known_compound=known is not None, typical_error_pct=q["mape"], within_20_pct=q["within20"],
        )
