"""Explicit source fields, timestamp normalization, and persisted data schemas."""

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

SOURCE_COLUMNS = [
    "open_time", "open", "high", "low", "close", "base_volume", "close_time",
    "quote_volume", "trade_count", "taker_base_volume", "taker_quote_volume", "ignore",
]
NUMERIC_COLUMNS = SOURCE_COLUMNS[1:6] + SOURCE_COLUMNS[7:11]
UTC_TIMESTAMP = pa.timestamp("ns", tz="UTC")
BAR_FIELDS = {
    "open_time": UTC_TIMESTAMP, "bar_end": UTC_TIMESTAMP,
    **{column: pa.float64() for column in NUMERIC_COLUMNS},
    "observed": pa.bool_(), "bar_valid": pa.bool_(), "log_return": pa.float64(),
}
DAILY_FIELDS = {
    "date": UTC_TIMESTAMP, "rv": pa.float64(), "volatility_percent": pa.float64(),
    "valid_day": pa.bool_(), "expected_bars": pa.int64(), "observed_bars": pa.int64(),
    "valid_bars": pa.int64(), "valid_returns": pa.int64(), "reasons": pa.string(),
}
PREDICTION_FIELDS = {
    "target_date": UTC_TIMESTAMP, "target_end": UTC_TIMESTAMP,
    "logical_cutoff": UTC_TIMESTAMP, "max_source_bar_end": UTC_TIMESTAMP,
    "executed_at": UTC_TIMESTAMP, "raw_variance_forecast": pa.float64(),
    "variance_forecast": pa.float64(), "volatility_forecast_percent": pa.float64(),
    "origin_eligible": pa.bool_(), "common_origin_eligible": pa.bool_(),
}


def normalize_timestamps(values: pd.Series, unit: str) -> pd.Series:
    """Parse an explicitly declared source unit; never guess from integer magnitude."""
    if unit not in {"ms", "us"}:
        raise ValueError("Timestamp unit must be explicitly ms or us.")
    text = values.astype("string")
    integers = text.str.fullmatch(r"[0-9]+", na=False)
    numeric = pd.to_numeric(text.where(integers), errors="coerce")
    return pd.to_datetime(numeric, unit=unit, utc=True, errors="coerce").astype("datetime64[ns, UTC]")


def save_table(frame: pd.DataFrame, path, required_fields=None):
    """Validate important field types while preserving diagnostic/provenance columns."""
    table = pa.Table.from_pandas(frame, preserve_index=False)
    for name, dtype in (required_fields or {}).items():
        if name not in table.column_names:
            raise ValueError(f"Required persisted field missing: {name}")
        index = table.column_names.index(name)
        table = table.set_column(index, pa.field(name, dtype), table[name].cast(dtype, safe=True))
    metadata = {**(table.schema.metadata or {}), b"eth_volatility_lab_schema": b"1"}
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    pq.write_table(table.replace_schema_metadata(metadata), temporary, compression="zstd")
    temporary.replace(path)
