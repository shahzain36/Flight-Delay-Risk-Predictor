import argparse
import json
import os
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def _first_existing_col(df: pd.DataFrame, candidates: Iterable[str]) -> Optional[str]:
    lower_to_actual = {c.lower(): c for c in df.columns}
    for name in candidates:
        hit = lower_to_actual.get(name.lower())
        if hit is not None:
            return hit
    return None


def _as_datetime_from_date_and_time(
    df: pd.DataFrame,
    date_col: str,
    time_col: str,
) -> pd.Series:
    """
    Build a timezone-naive pandas datetime from (date) + (HHMM or HH:MM).
    Works for common airline datasets: e.g. FL_DATE + CRSDepTime.
    """
    d = pd.to_datetime(df[date_col], errors="coerce")
    t_raw = df[time_col]

    # Typical formats:
    # - int 0..2359 (e.g., 515 == 05:15)
    # - string "0515", "5", "05:15"
    t = t_raw.astype("string")
    t = t.str.strip()

    # Normalize to 4-digit HHMM when possible
    t_hhmm = t.str.replace(":", "", regex=False)
    t_hhmm = t_hhmm.str.zfill(4)

    hh = pd.to_numeric(t_hhmm.str.slice(0, 2), errors="coerce")
    mm = pd.to_numeric(t_hhmm.str.slice(2, 4), errors="coerce")
    hh = hh.where((hh >= 0) & (hh <= 23))
    mm = mm.where((mm >= 0) & (mm <= 59))

    dt = d + pd.to_timedelta(hh.fillna(0).astype(int), unit="h") + pd.to_timedelta(
        mm.fillna(0).astype(int), unit="m"
    )
    dt = dt.where(d.notna() & hh.notna() & mm.notna())
    return dt


def _weather_severity_index(df: pd.DataFrame) -> pd.Series:
    """
    Compute a simple 0..1 weather severity index if weather columns exist.
    This intentionally uses only columns that may exist and falls back to 0.

    Supported columns (case-insensitive, first match wins per group):
    - wind_speed: WIND_SPEED, wind_speed, windspeed, WS
    - visibility: VISIBILITY, visibility, vis, VSB
    - precipitation: PRECIP, precipitation, prcp, rain, RAIN
    - snow: SNOW, snow, snowfall
    - temp_c: TEMP, temperature, temp_c, T

    If your dataset does not include raw weather measurements but includes
    aviation delay attribution columns (e.g. `weather_delay`), we also build
    a proxy severity index from that signal.
    """
    if df.empty:
        return pd.Series(dtype=float)

    wind_col = _first_existing_col(df, ["wind_speed", "windspeed", "wind", "ws", "wind_kts"])
    vis_col = _first_existing_col(df, ["visibility", "vis", "vsb"])
    prcp_col = _first_existing_col(df, ["precip", "precipitation", "prcp", "rain"])
    snow_col = _first_existing_col(df, ["snow", "snowfall"])
    temp_col = _first_existing_col(df, ["temp", "temperature", "temp_c"])
    wx_delay_col = _first_existing_col(df, ["weather_delay", "wx_delay"])

    severity = pd.Series(0.0, index=df.index)

    def _norm(s: pd.Series, q_hi: float, invert: bool = False) -> pd.Series:
        s = pd.to_numeric(s, errors="coerce").fillna(0.0)
        hi = float(np.nanquantile(s.to_numpy(), q_hi)) if len(s) else 0.0
        hi = hi if hi > 0 else 1.0
        x = (s / hi).clip(0, 1)
        return (1 - x) if invert else x

    # Heuristics: high wind/prcp/snow are bad; low visibility is bad; extreme temps mildly bad.
    if wind_col:
        severity = severity + 0.30 * _norm(df[wind_col], 0.95)
    if prcp_col:
        severity = severity + 0.25 * _norm(df[prcp_col], 0.95)
    if snow_col:
        severity = severity + 0.25 * _norm(df[snow_col], 0.95)
    if vis_col:
        severity = severity + 0.30 * _norm(df[vis_col], 0.95, invert=True)
    if temp_col:
        temp = pd.to_numeric(df[temp_col], errors="coerce")
        temp = temp.fillna(temp.median() if temp.notna().any() else 0.0)
        dev = (temp - temp.median()).abs()
        severity = severity + 0.10 * _norm(dev, 0.95)

    # Proxy: if the dataset includes "minutes of delay attributed to weather",
    # normalize it and treat it as an indicator of severity.
    if wx_delay_col:
        severity = severity + 0.50 * _norm(df[wx_delay_col], 0.95)

    return severity.clip(0, 1)


def _is_peak_hour(dep_hour: pd.Series) -> pd.Series:
    # Typical commuter + evening peaks (can be adjusted)
    return dep_hour.isin([6, 7, 8, 9, 16, 17, 18, 19]).astype(int)


def _holiday_indicator(dates: pd.Series, country: str = "US") -> pd.Series:
    """
    Optional holiday indicator. If the `holidays` package isn't installed,
    this returns zeros. For academic evaluation and local runs, this keeps
    the pipeline resilient.
    """
    try:
        import holidays  # type: ignore
    except Exception:
        return pd.Series(0, index=dates.index, dtype=int)

    d = pd.to_datetime(dates, errors="coerce")
    years = sorted({int(y) for y in d.dt.year.dropna().unique()})
    if not years:
        return pd.Series(0, index=dates.index, dtype=int)
    h = holidays.country_holidays(country, years=years)
    return d.dt.date.map(lambda x: 1 if x in h else 0).fillna(0).astype(int)


@dataclass
class ColumnMap:
    date: str
    sched_dep_time: str
    airline: str
    origin: str
    dest: str
    distance: str
    dep_delay: Optional[str]
    arr_delay: Optional[str]
    delay_minutes: Optional[str]
    delayed_label: Optional[str]
    tail: Optional[str]
    sched_arr_time: Optional[str]


def infer_column_map(df: pd.DataFrame) -> ColumnMap:
    date = _first_existing_col(df, ["flightdate", "fl_date", "date", "flight_date"])
    sched_dep_time = _first_existing_col(
        df,
        [
            "crs_dep_time",
            "crsdeptime",
            "crsdeptime",
            "sched_dep_time",
            "scheduled_departure",
            "dep_time_scheduled",
        ],
    )
    airline = _first_existing_col(df, ["op_unique_carrier", "uniquecarrier", "carrier", "airline", "airline_code"])
    origin = _first_existing_col(df, ["origin", "origin_airport", "from", "from_airport"])
    dest = _first_existing_col(df, ["dest", "destination", "dest_airport", "to", "to_airport"])
    distance = _first_existing_col(df, ["distance", "dist"])

    dep_delay = _first_existing_col(df, ["dep_delay", "depdelay"])
    arr_delay = _first_existing_col(df, ["arr_delay", "arrdelay"])

    # Prefer arrival delay if available (common definition of "flight delayed")
    delay_minutes = arr_delay or dep_delay or _first_existing_col(
        df, ["delay_minutes", "delay"]
    )
    delayed_label = _first_existing_col(df, ["is_delayed", "delayed", "delay_label", "target"])

    tail = _first_existing_col(df, ["tailnum", "tail_num", "aircraft_id", "aircraft"])
    sched_arr_time = _first_existing_col(
        df,
        ["crs_arr_time", "crsarrtime", "sched_arr_time", "scheduled_arrival", "arr_time_scheduled"],
    )

    missing = [k for k, v in {
        "date": date,
        "sched_dep_time": sched_dep_time,
        "airline": airline,
        "origin": origin,
        "dest": dest,
        "distance": distance,
    }.items() if v is None]
    if missing:
        raise ValueError(
            "Missing required columns for a realistic flight dataset. "
            f"Could not infer: {missing}. "
            "Please ensure your dataset includes at least date, scheduled departure time, "
            "airline, origin, destination, and distance."
        )

    return ColumnMap(
        date=date,
        sched_dep_time=sched_dep_time,
        airline=airline,
        origin=origin,
        dest=dest,
        distance=distance,
        dep_delay=dep_delay,
        arr_delay=arr_delay,
        delay_minutes=delay_minutes,
        delayed_label=delayed_label,
        tail=tail,
        sched_arr_time=sched_arr_time,
    )


def build_target(df: pd.DataFrame, cmap: ColumnMap, delay_threshold_min: int = 15) -> Tuple[pd.Series, str]:
    """
    Return (y, target_name).
    Preference:
    1) Provided binary label (delayed_label)
    2) Derived from delay minutes (delay_minutes >= threshold)
    """
    if cmap.delayed_label and cmap.delayed_label in df.columns:
        y = pd.to_numeric(df[cmap.delayed_label], errors="coerce")
        y = y.fillna(0).astype(int).clip(0, 1)
        return y, cmap.delayed_label

    if cmap.delay_minutes and cmap.delay_minutes in df.columns:
        dm = pd.to_numeric(df[cmap.delay_minutes], errors="coerce")
        # If delay minutes is missing (common for cancelled/diverted flights),
        # mark target as missing so the row can be dropped cleanly.
        y = (dm >= delay_threshold_min).astype("Int64")
        y = y.where(dm.notna())
        return y, f"derived_delayed_{delay_threshold_min}m"

    raise ValueError(
        "Could not infer a target column. Please include either a binary delayed label "
        "(e.g. `is_delayed`) or a delay minutes column (e.g. `ArrDelay`, `DepDelay`)."
    )


def clean_dataframe(df: pd.DataFrame, cmap: ColumnMap) -> pd.DataFrame:
    out = df.copy()

    # Standardize core types
    out[cmap.distance] = pd.to_numeric(out[cmap.distance], errors="coerce")
    out[cmap.airline] = out[cmap.airline].astype("string").str.strip()
    out[cmap.origin] = out[cmap.origin].astype("string").str.strip()
    out[cmap.dest] = out[cmap.dest].astype("string").str.strip()

    # Drop rows missing essentials
    essentials = [cmap.date, cmap.sched_dep_time, cmap.airline, cmap.origin, cmap.dest, cmap.distance]
    out = out.dropna(subset=essentials)
    out = out[out[cmap.distance].notna() & (out[cmap.distance] > 0)]

    # If present, exclude cancelled/diverted flights for a clean "delay" target
    cancelled_col = _first_existing_col(out, ["cancelled", "canceled"])
    diverted_col = _first_existing_col(out, ["diverted"])
    if cancelled_col:
        out = out[pd.to_numeric(out[cancelled_col], errors="coerce").fillna(0).astype(int) == 0]
    if diverted_col:
        out = out[pd.to_numeric(out[diverted_col], errors="coerce").fillna(0).astype(int) == 0]

    return out


def feature_engineering_pandas(
    df: pd.DataFrame,
    cmap: ColumnMap,
    *,
    delay_threshold_min: int = 15,
    holiday_country: str = "US",
) -> Tuple[pd.DataFrame, Dict]:
    """
    Create a realistic feature set using pandas operations.

    Returns:
    - feature_df: a new dataframe containing engineered features + key columns for lookups
    - metadata: lookup tables for app-time features (traffic index, rolling avg)
    """
    d = df.copy()
    d["_row_id"] = np.arange(len(d), dtype=int)

    # --- Basic time features (from scheduled departure) ---
    sched_dep_dt = _as_datetime_from_date_and_time(d, cmap.date, cmap.sched_dep_time)
    d["sched_dep_dt"] = sched_dep_dt
    d["dep_hour"] = sched_dep_dt.dt.hour.astype("Int64")
    d["day_of_week"] = sched_dep_dt.dt.dayofweek.astype("Int64")  # Monday=0
    d["month"] = sched_dep_dt.dt.month.astype("Int64")

    # --- Weather severity index (0..1) ---
    d["weather_severity"] = _weather_severity_index(d)

    # --- Peak hour indicator ---
    d["is_peak_hour"] = _is_peak_hour(d["dep_hour"].astype(int, errors="ignore"))

    # --- Holiday indicator (optional) ---
    d["is_holiday"] = _holiday_indicator(d[cmap.date], country=holiday_country)

    # --- Previous flight delay (best-effort) ---
    # If a delay-minutes column exists, create a shifted delay within an aircraft (tail)
    # or within (airline, origin, dest) as a fallback.
    # For history-based features we want a "past delay signal". Prefer departure delay.
    history_delay_col = None
    if cmap.dep_delay and cmap.dep_delay in d.columns:
        history_delay_col = cmap.dep_delay
    elif cmap.delay_minutes and cmap.delay_minutes in d.columns:
        history_delay_col = cmap.delay_minutes

    if history_delay_col:
        d["_delay_minutes"] = pd.to_numeric(d[history_delay_col], errors="coerce")
    else:
        d["_delay_minutes"] = np.nan

    # Current departure delay (known at departure time). Only add if present in dataset.
    if cmap.dep_delay and cmap.dep_delay in d.columns:
        d["current_dep_delay"] = pd.to_numeric(d[cmap.dep_delay], errors="coerce")
    else:
        d["current_dep_delay"] = np.nan

    if cmap.tail and cmap.tail in d.columns and d["sched_dep_dt"].notna().any():
        key = cmap.tail
        d[key] = d[key].astype("string").str.strip()
        d["prev_flight_delay"] = (
            d.sort_values(["sched_dep_dt"])
            .groupby(key, sort=False)["_delay_minutes"]
            .shift(1)
        )
    else:
        d["prev_flight_delay"] = (
            d.sort_values(["sched_dep_dt"])
            .groupby([cmap.airline, cmap.origin, cmap.dest], sort=False)["_delay_minutes"]
            .shift(1)
        )

    # --- Aircraft turnaround buffer (best-effort) ---
    # If we can infer previous scheduled arrival and current scheduled departure for same tail,
    # turnaround buffer = current_sched_dep - prev_sched_arr (minutes), clipped.
    if cmap.tail and cmap.sched_arr_time and (cmap.tail in d.columns) and (cmap.sched_arr_time in d.columns):
        d["sched_arr_dt"] = _as_datetime_from_date_and_time(d, cmap.date, cmap.sched_arr_time)
        prev_arr = d.groupby(cmap.tail, sort=False)["sched_arr_dt"].shift(1)
        buf_min = (d["sched_dep_dt"] - prev_arr).dt.total_seconds() / 60.0
        d["turnaround_buffer_min"] = buf_min.clip(lower=0, upper=6 * 60)
    else:
        d["turnaround_buffer_min"] = np.nan

    # --- Airport Traffic Index (0..1) ---
    # flights per origin-airport per hour, normalized by global max.
    d["origin_hour_bucket"] = d["sched_dep_dt"].dt.floor("h")
    traffic = (
        d.dropna(subset=["origin_hour_bucket"])
        .groupby([cmap.origin, "origin_hour_bucket"], sort=False)
        .size()
        .rename("flights_this_hour")
        .reset_index()
    )
    max_traffic = float(traffic["flights_this_hour"].max()) if not traffic.empty else 1.0
    max_traffic = max(max_traffic, 1.0)
    traffic["airport_traffic_index"] = (traffic["flights_this_hour"] / max_traffic).clip(0, 1)
    d = d.merge(
        traffic[[cmap.origin, "origin_hour_bucket", "airport_traffic_index"]],
        on=[cmap.origin, "origin_hour_bucket"],
        how="left",
    )

    # --- Rolling delay average (past 3 hours) ---
    # Use delay minutes; compute on origin airport over time, shift(1) to prevent leakage.
    d["rolling_delay_avg_3h"] = np.nan
    if d["_delay_minutes"].notna().any():
        dd = d.dropna(subset=["sched_dep_dt"]).copy()
        dd = dd.sort_values("sched_dep_dt")
        # Set index for time-based rolling
        dd["_delay_minutes_filled"] = dd["_delay_minutes"].fillna(0.0)
        rolled = (
            dd.set_index("sched_dep_dt")
            .groupby(cmap.origin)["_delay_minutes_filled"]
            .apply(lambda s: s.shift(1).rolling("3h", min_periods=1).mean())
            .reset_index(level=0, drop=True)
        )
        d.loc[dd.index, "rolling_delay_avg_3h"] = rolled.to_numpy()

    # Restore original row order so features align with target y
    d = d.sort_values("_row_id")

    # --- Final feature frame ---
    features = pd.DataFrame(
        {
            "airline": d[cmap.airline],
            "origin": d[cmap.origin],
            "destination": d[cmap.dest],
            "distance": d[cmap.distance].astype(float),
            "dep_hour": d["dep_hour"].astype(float),
            "day_of_week": d["day_of_week"].astype(float),
            "month": d["month"].astype(float),
            "airport_traffic_index": d["airport_traffic_index"].astype(float),
            "rolling_delay_avg_3h": pd.to_numeric(d["rolling_delay_avg_3h"], errors="coerce"),
            "weather_severity": d["weather_severity"].astype(float),
            "prev_flight_delay": pd.to_numeric(d["prev_flight_delay"], errors="coerce"),
            "turnaround_buffer_min": pd.to_numeric(d["turnaround_buffer_min"], errors="coerce"),
            "current_dep_delay": pd.to_numeric(d["current_dep_delay"], errors="coerce"),
            "is_peak_hour": pd.to_numeric(d["is_peak_hour"], errors="coerce").fillna(0).astype(int),
            "is_holiday": pd.to_numeric(d["is_holiday"], errors="coerce").fillna(0).astype(int),
        }
    )

    # If a requested feature cannot be computed from the dataset (e.g. no tail number),
    # do NOT invent it. Instead, drop features that are entirely missing.
    all_missing_cols = [c for c in features.columns if features[c].isna().all()]
    if all_missing_cols:
        features = features.drop(columns=all_missing_cols)

    # For app-time lookups (congestion and rolling avg), build aggregated tables
    traffic_lookup = (
        traffic.assign(hour=traffic["origin_hour_bucket"].dt.hour)
        .groupby([cmap.origin, "hour"], as_index=False)["airport_traffic_index"]
        .mean()
        .rename(columns={cmap.origin: "origin"})
    )

    rolling_lookup = (
        pd.DataFrame(
            {
                "origin": d[cmap.origin],
                "hour": d["sched_dep_dt"].dt.hour,
                "rolling_delay_avg_3h": pd.to_numeric(d["rolling_delay_avg_3h"], errors="coerce"),
            }
        )
        .dropna(subset=["origin", "hour"])
        .groupby(["origin", "hour"], as_index=False)["rolling_delay_avg_3h"]
        .mean()
    )

    metadata = {
        "delay_threshold_min": delay_threshold_min,
        "traffic_max_flights_per_hour": max_traffic,
        "traffic_lookup_origin_hour": traffic_lookup,
        "rolling_lookup_origin_hour": rolling_lookup,
        "holiday_country": holiday_country,
        "column_map": {
            "date": cmap.date,
            "sched_dep_time": cmap.sched_dep_time,
            "airline": cmap.airline,
            "origin": cmap.origin,
            "dest": cmap.dest,
            "distance": cmap.distance,
            "delay_minutes": cmap.delay_minutes,
            "delayed_label": cmap.delayed_label,
            "tail": cmap.tail,
            "sched_arr_time": cmap.sched_arr_time,
        },
        "feature_columns": list(features.columns),
    }
    return features, metadata


def build_preprocessor(feature_df: pd.DataFrame) -> Tuple[ColumnTransformer, List[str], List[str]]:
    categorical_all = ["airline", "origin", "destination"]
    numeric_all = [
        "distance",
        "dep_hour",
        "day_of_week",
        "month",
        "airport_traffic_index",
        "rolling_delay_avg_3h",
        "weather_severity",
        "prev_flight_delay",
        "turnaround_buffer_min",
        "current_dep_delay",
        "is_peak_hour",
        "is_holiday",
    ]
    categorical = [c for c in categorical_all if c in feature_df.columns]
    numeric = [c for c in numeric_all if c in feature_df.columns]
    if not categorical:
        raise ValueError("No categorical features available after feature engineering.")
    if not numeric:
        raise ValueError("No numeric features available after feature engineering.")

    cat_pipe = Pipeline(
        steps=[
            ("impute", SimpleImputer(strategy="most_frequent")),
            # min_frequency reduces one-hot dimensionality for large airport vocabularies
            ("onehot", OneHotEncoder(handle_unknown="ignore", min_frequency=200, sparse_output=True)),
        ]
    )
    num_pipe = Pipeline(
        steps=[
            ("impute", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
        ]
    )

    pre = ColumnTransformer(
        transformers=[
            ("cat", cat_pipe, categorical),
            ("num", num_pipe, numeric),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )
    return pre, categorical, numeric


def evaluate_binary(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> Dict[str, float]:
    y_pred = (y_prob >= threshold).astype(int)
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, y_prob)),
    }


def load_dataset(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Dataset not found at: {path}")
    if path.lower().endswith(".csv"):
        return pd.read_csv(path)
    if path.lower().endswith(".parquet"):
        return pd.read_parquet(path)
    if path.lower().endswith(".xlsx"):
        return pd.read_excel(path)
    raise ValueError("Unsupported dataset format. Use CSV, Parquet, or Excel.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Train flight delay prediction models.")
    parser.add_argument("--data-path", type=str, required=True, help="Path to dataset (CSV/Parquet/XLSX).")
    parser.add_argument("--out-dir", type=str, default="artifacts", help="Output directory for saved artifacts.")
    parser.add_argument("--delay-threshold-min", type=int, default=15, help="Delay threshold in minutes to label as delayed.")
    parser.add_argument("--test-size", type=float, default=0.2, help="Test split fraction.")
    parser.add_argument("--random-state", type=int, default=42, help="Random seed.")
    parser.add_argument("--holiday-country", type=str, default="US", help="Holiday calendar country code (default: US).")
    parser.add_argument("--cv-folds", type=int, default=3, help="CV folds for tuning (smaller = faster).")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)

    df_raw = load_dataset(args.data_path)
    cmap = infer_column_map(df_raw)
    df = clean_dataframe(df_raw, cmap)

    y, target_name = build_target(df, cmap, delay_threshold_min=args.delay_threshold_min)
    X_feat, metadata = feature_engineering_pandas(
        df,
        cmap,
        delay_threshold_min=args.delay_threshold_min,
        holiday_country=args.holiday_country,
    )

    # Align and drop rows with missing target
    y = y.reset_index(drop=True)
    X_feat = X_feat.reset_index(drop=True)
    keep = y.notna()
    X_feat = X_feat.loc[keep].reset_index(drop=True)
    y = y.loc[keep].astype(int).reset_index(drop=True)

    X_train, X_test, y_train, y_test = train_test_split(
        X_feat,
        y,
        test_size=args.test_size,
        random_state=args.random_state,
        stratify=y,
    )

    preprocessor, _, _ = build_preprocessor(X_train)
    X_train_t = preprocessor.fit_transform(X_train)
    X_test_t = preprocessor.transform(X_test)

    cv = StratifiedKFold(n_splits=args.cv_folds, shuffle=True, random_state=args.random_state)

    models_and_grids = [
        (
            "logreg",
            LogisticRegression(max_iter=2000, class_weight="balanced"),
            {"C": [0.5, 1.0, 2.0]},
        ),
        (
            "random_forest",
            RandomForestClassifier(
                n_estimators=250,
                random_state=args.random_state,
                n_jobs=-1,
                class_weight="balanced_subsample",
            ),
            {"max_depth": [None, 18], "min_samples_leaf": [1, 3]},
        ),
        (
            "grad_boost",
            GradientBoostingClassifier(random_state=args.random_state),
            {"n_estimators": [120, 200], "learning_rate": [0.05, 0.1], "max_depth": [2]},
        ),
    ]

    # Optional: XGBoost (typically strongest for this dataset, especially with dep_delay)
    try:
        from xgboost import XGBClassifier  # type: ignore

        models_and_grids.append(
            (
                "xgboost",
                XGBClassifier(
                    n_estimators=400,
                    learning_rate=0.05,
                    max_depth=5,
                    subsample=0.9,
                    colsample_bytree=0.8,
                    reg_lambda=1.0,
                    min_child_weight=1.0,
                    eval_metric="logloss",
                    tree_method="hist",
                    random_state=args.random_state,
                    n_jobs=1,
                ),
                {
                    "max_depth": [4, 5, 6],
                    "subsample": [0.8, 0.9],
                    "colsample_bytree": [0.7, 0.8],
                },
            )
        )
    except Exception:
        pass

    results: List[Dict[str, object]] = []
    fitted: Dict[str, object] = {}

    for name, model, grid in models_and_grids:
        X_train_for_model = X_train_t
        if name == "grad_boost" and hasattr(X_train_t, "toarray"):
            X_train_for_model = X_train_t.toarray()

        gs = GridSearchCV(
            estimator=model,
            param_grid=grid,
            scoring="roc_auc",
            cv=cv,
            n_jobs=1,
            verbose=1,
        )
        gs.fit(X_train_for_model, y_train)
        best = gs.best_estimator_
        fitted[name] = best

        # GradientBoostingClassifier expects dense arrays; others work with sparse.
        X_test_for_model = X_test_t
        if name == "grad_boost" and hasattr(X_test_t, "toarray"):
            X_test_for_model = X_test_t.toarray()

        prob = best.predict_proba(X_test_for_model)[:, 1]
        metrics = evaluate_binary(y_test.to_numpy(), prob)
        results.append(
            {
                "model": name,
                "best_params": gs.best_params_,
                **metrics,
            }
        )

    results_df = pd.DataFrame(results).sort_values("roc_auc", ascending=False).reset_index(drop=True)
    best_model_name = str(results_df.loc[0, "model"])
    best_model = fitted[best_model_name]

    # Persist artifacts
    joblib.dump(preprocessor, os.path.join(args.out_dir, "preprocess.joblib"))
    joblib.dump(best_model, os.path.join(args.out_dir, "best_model.joblib"))
    joblib.dump(metadata, os.path.join(args.out_dir, "feature_metadata.joblib"))
    results_df.to_csv(os.path.join(args.out_dir, "model_comparison.csv"), index=False)

    summary = {
        "target": target_name,
        "best_model": best_model_name,
        "results": results,
    }
    with open(os.path.join(args.out_dir, "training_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("\n=== Model Comparison (sorted by ROC-AUC) ===")
    print(results_df.to_string(index=False))
    print(f"\nBest model: {best_model_name}")
    print(f"Artifacts saved to: {os.path.abspath(args.out_dir)}")


if __name__ == "__main__":
    main()
