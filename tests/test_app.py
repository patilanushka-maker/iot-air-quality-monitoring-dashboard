"""Integration tests for the Streamlit dashboard module (air_quality.app)."""

import copy
import csv
import importlib
import io
from pathlib import Path
import sys
import pandas as pd
import pytest

from air_quality import app
from air_quality.data_manager import (
    CSV_COLUMNS,
    DEFAULT_DATA_FILE,
    load_sensor_readings,
    save_sensor_reading,
)


def _make_record(timestamp: str = "2026-01-01T12:00:00+00:00", **overrides) -> dict:
    """Create a predictable valid simulated sensor record."""
    record = {
        "timestamp": timestamp,
        "data_source": "simulated",
        "pm25": 45.0,
        "pm10": 75.0,
        "co": 2.0,
        "co2": 600.0,
        "temperature": 25.0,
        "humidity": 50.0,
    }
    record.update(overrides)
    return record


class _FakeColumn:
    """Minimal stand-in for a Streamlit column container."""

    def __init__(self, metrics: list, charts: list):
        self._metrics = metrics
        self._charts = charts

    def metric(self, label, value):
        self._metrics.append((label, value))

    def markdown(self, _text):
        pass

    def line_chart(self, data, *, x=None, y=None, x_label=None, y_label=None):
        self._charts.append(
            {
                "rows": len(data),
                "x": x,
                "y": y,
                "x_label": x_label,
                "y_label": y_label,
            }
        )


class _FakeStreamlit:
    """Lightweight fake Streamlit module for testing app.main() without Streamlit internals."""

    def __init__(self, button_clicked: bool = False, session_state: dict | None = None):
        self.button_clicked = button_clicked
        self.session_state = {} if session_state is None else session_state
        self.titles: list[str] = []
        self.warnings: list[str] = []
        self.infos: list[str] = []
        self.successes: list[str] = []
        self.errors: list[str] = []
        self.metrics: list[tuple] = []
        self.charts: list[dict] = []
        self.downloads: list[dict] = []

    def set_page_config(self, **_kwargs):
        pass

    def title(self, text):
        self.titles.append(text)

    def write(self, _text):
        pass

    def warning(self, text):
        self.warnings.append(text)

    def info(self, text):
        self.infos.append(text)

    def success(self, text):
        self.successes.append(text)

    def error(self, text):
        self.errors.append(text)

    def subheader(self, _text):
        pass

    def caption(self, _text):
        pass

    def divider(self):
        pass

    def button(self, _label, **_kwargs):
        return self.button_clicked

    def download_button(self, *, label, data, file_name, mime):
        self.downloads.append(
            {
                "label": label,
                "data": data,
                "file_name": file_name,
                "mime": mime,
            }
        )
        return False

    def columns(self, count: int):
        return [_FakeColumn(self.metrics, self.charts) for _ in range(count)]


def test_evaluate_reading_connects_validation_aqi_and_alert():
    """evaluate_reading validates a record and returns matching AQI and alert outputs."""
    record = _make_record(pm25=75.0, pm10=100.0)
    snapshot = app.evaluate_reading(record)

    assert snapshot["reading"]["pm25"] == 75.0
    assert snapshot["aqi"]["indicative_aqi"] == pytest.approx(150.0)
    assert snapshot["aqi"]["category"] == "Moderately Polluted"
    assert snapshot["aqi"]["is_official_cpcb_aqi"] is False
    assert snapshot["alert"]["alert_level"] == "Advisory"
    assert snapshot["alert"]["is_official_warning"] is False
    assert snapshot["alert"]["data_source"] == "simulated"


def test_generate_and_store_reading_saves_to_temporary_csv(tmp_path: Path):
    """Explicit generation validates, evaluates, and saves a reading to CSV."""
    csv_path = tmp_path / "dashboard_test.csv"
    result = app.generate_and_store_reading(file_path=csv_path, seed=42)

    assert result["saved"] is True
    assert result["reading"]["data_source"] == "simulated"
    assert result["aqi"]["is_official_cpcb_aqi"] is False
    assert result["alert"]["is_official_warning"] is False

    stored = load_sensor_readings(file_path=csv_path)
    assert len(stored) == 1
    assert stored[0] == result["reading"]


def test_generate_and_store_reading_handles_identical_duplicate(tmp_path: Path, monkeypatch):
    """If an identical reading is generated twice, duplicate storage returns saved=False."""
    csv_path = tmp_path / "dup.csv"
    fixed_record = _make_record()
    monkeypatch.setattr(app, "generate_sensor_reading", lambda seed=None: dict(fixed_record))

    first = app.generate_and_store_reading(file_path=csv_path)
    second = app.generate_and_store_reading(file_path=csv_path)

    assert first["saved"] is True
    assert second["saved"] is False
    assert len(load_sensor_readings(file_path=csv_path)) == 1


def test_load_dashboard_history_missing_and_populated(tmp_path: Path):
    """load_dashboard_history handles missing files without writing and loads latest saved record."""
    csv_path = tmp_path / "history.csv"

    empty_history = app.load_dashboard_history(file_path=csv_path)
    assert empty_history["total_count"] == 0
    assert empty_history["has_history"] is False
    assert empty_history["latest_timestamp"] is None
    assert empty_history["latest_snapshot"] is None
    assert not csv_path.exists()

    save_sensor_reading(_make_record(timestamp="2026-01-01T12:00:00+00:00", pm25=15.0, pm10=25.0), file_path=csv_path)
    save_sensor_reading(_make_record(timestamp="2026-01-01T12:05:00+00:00", pm25=75.0, pm10=100.0), file_path=csv_path)

    populated = app.load_dashboard_history(file_path=csv_path)
    assert populated["total_count"] == 2
    assert populated["has_history"] is True
    assert populated["latest_timestamp"] == "2026-01-01T12:05:00+00:00"
    assert populated["latest_snapshot"]["aqi"]["category"] == "Moderately Polluted"
    assert populated["latest_snapshot"]["alert"]["alert_level"] == "Advisory"


def test_importing_app_does_not_generate_or_modify_default_csv():
    """Reloading air_quality.app never creates or modifies data/simulated_readings.csv."""
    existed_before = DEFAULT_DATA_FILE.exists()
    size_before = DEFAULT_DATA_FILE.stat().st_size if existed_before else None

    importlib.reload(app)

    assert DEFAULT_DATA_FILE.exists() == existed_before
    if existed_before:
        assert DEFAULT_DATA_FILE.stat().st_size == size_before


def test_main_initial_load_does_not_generate_or_save(tmp_path: Path, monkeypatch):
    """Initial page render with no history displays notice and writes nothing."""
    csv_path = tmp_path / "empty_start.csv"
    fake_st = _FakeStreamlit(button_clicked=False)
    monkeypatch.setitem(sys.modules, "streamlit", fake_st)

    app.main(data_file=csv_path)

    assert not csv_path.exists()
    assert app.SIMULATION_BANNER_TEXT in fake_st.warnings
    assert fake_st.session_state["latest_snapshot"] is None
    assert fake_st.downloads == []
    assert any("Generate New Reading" in msg for msg in fake_st.infos)


def test_main_button_click_saves_and_rerun_preserves_state_without_extra_write(
    tmp_path: Path, monkeypatch
):
    """Clicking Generate New Reading saves 1 record; a subsequent rerun preserves state without saving again."""
    csv_path = tmp_path / "session_flow.csv"
    shared_state: dict = {}

    # 1. Explicit button click
    st_click = _FakeStreamlit(button_clicked=True, session_state=shared_state)
    monkeypatch.setitem(sys.modules, "streamlit", st_click)
    app.main(data_file=csv_path)

    assert csv_path.exists()
    assert len(load_sensor_readings(file_path=csv_path)) == 1
    first_snapshot = shared_state["latest_snapshot"]
    assert first_snapshot is not None

    # 2. Normal Streamlit rerun (button not clicked)
    st_rerun = _FakeStreamlit(button_clicked=False, session_state=shared_state)
    monkeypatch.setitem(sys.modules, "streamlit", st_rerun)
    app.main(data_file=csv_path)

    assert len(load_sensor_readings(file_path=csv_path)) == 1
    assert shared_state["latest_snapshot"] == first_snapshot


def test_main_handles_corrupt_csv_without_crashing(tmp_path: Path, monkeypatch):
    """Malformed CSV content displays a clear Streamlit error instead of crashing."""
    bad_csv = tmp_path / "corrupt.csv"
    bad_csv.write_text("bad,header\n1,2\n", encoding="utf-8")

    fake_st = _FakeStreamlit(button_clicked=False)
    monkeypatch.setitem(sys.modules, "streamlit", fake_st)

    app.main(data_file=bad_csv)

    assert any("Unable to load historical CSV records" in msg for msg in fake_st.errors)
    assert fake_st.session_state["latest_snapshot"] is None
    assert fake_st.charts == []
    assert fake_st.downloads == []


def test_prepare_historical_chart_data_empty_dataset():
    """Empty input returns an empty DataFrame with exact chart columns and UTC datetime dtype."""
    df = app.prepare_historical_chart_data([])

    assert isinstance(df, pd.DataFrame)
    assert df.empty
    assert tuple(df.columns) == app.CHART_COLUMNS
    assert str(df["timestamp"].dtype) == "datetime64[ns, UTC]"


def test_prepare_historical_chart_data_single_record():
    """A single valid historical record prepares cleanly with exact indicative AQI."""
    record = _make_record(pm25=45.0, pm10=75.0)
    df = app.prepare_historical_chart_data([record])

    assert len(df) == 1
    assert tuple(df.columns) == app.CHART_COLUMNS
    assert isinstance(df["timestamp"].dtype, pd.DatetimeTZDtype)
    assert df.loc[0, "pm25"] == pytest.approx(45.0)
    assert df.loc[0, "pm10"] == pytest.approx(75.0)
    assert df.loc[0, "indicative_aqi"] == pytest.approx(75.0)


def test_prepare_historical_chart_data_chronological_order_and_aqi():
    """Out-of-order records are sorted chronologically and compute exact indicative AQI."""
    records = [
        _make_record(timestamp="2026-01-01T12:05:00+00:00", pm25=75.0, pm10=100.0),
        _make_record(timestamp="2026-01-01T12:00:00+00:00", pm25=15.0, pm10=25.0),
        _make_record(timestamp="2026-01-01T12:02:00+00:00", pm25=30.0, pm10=300.0),
    ]
    snapshot = copy.deepcopy(records)

    df = app.prepare_historical_chart_data(records)

    # Original input records must remain untouched.
    assert records == snapshot
    assert len(df) == 3
    assert df["timestamp"].is_monotonic_increasing
    assert list(df["indicative_aqi"]) == [
        pytest.approx(25.0),
        pytest.approx(250.0),
        pytest.approx(150.0),
    ]


def test_prepare_historical_chart_data_rejects_invalid_records():
    """Invalid historical records raise ValueError instead of fabricating chart data."""
    bad = _make_record(pm25=-10.0)
    with pytest.raises(ValueError, match="pm25"):
        app.prepare_historical_chart_data([bad])


def test_displaying_historical_charts_renders_all_seven_without_generating_or_writing(
    tmp_path: Path, monkeypatch
):
    """Rendering historical charts uses saved CSV only and never generates or writes new readings."""
    csv_path = tmp_path / "charts.csv"
    save_sensor_reading(_make_record(timestamp="2026-01-01T12:00:00+00:00", pm25=15.0, pm10=25.0), file_path=csv_path)
    save_sensor_reading(_make_record(timestamp="2026-01-01T12:01:00+00:00", pm25=75.0, pm10=100.0), file_path=csv_path)
    original_bytes = csv_path.read_bytes()

    def _forbid_generation(*_args, **_kwargs):
        raise AssertionError("generate_sensor_reading must not be called while displaying charts")

    monkeypatch.setattr(app, "generate_sensor_reading", _forbid_generation)
    fake_st = _FakeStreamlit(button_clicked=False)
    monkeypatch.setitem(sys.modules, "streamlit", fake_st)

    app.main(data_file=csv_path)

    assert len(fake_st.charts) == 7
    assert [c["y"] for c in fake_st.charts] == [
        "pm25",
        "pm10",
        "indicative_aqi",
        "co",
        "co2",
        "temperature",
        "humidity",
    ]
    assert all(c["x"] == "timestamp" and c["rows"] == 2 for c in fake_st.charts)
    assert csv_path.read_bytes() == original_bytes
    assert len(fake_st.downloads) == 1
    assert fake_st.downloads[0]["file_name"] == app.DOWNLOAD_FILENAME
    assert fake_st.downloads[0]["mime"] == "text/csv"


def test_prepare_csv_download_bytes_empty_returns_none():
    """Empty history returns None so no active download button is displayed."""
    assert app.prepare_csv_download_bytes([]) is None


def test_prepare_csv_download_bytes_single_record_headers_and_values():
    """Single-record export has exact CSV_COLUMNS order, UTF-8 encoding, and simulated marker."""
    record = _make_record(timestamp="2026-01-01T12:00:00+00:00", pm25=22.5, pm10=45.0)
    raw_bytes = app.prepare_csv_download_bytes([record])

    assert isinstance(raw_bytes, bytes)
    text = raw_bytes.decode("utf-8")
    rows = list(csv.reader(io.StringIO(text)))
    assert tuple(rows[0]) == CSV_COLUMNS
    assert len(rows) == 2
    assert rows[1][0] == "2026-01-01T12:00:00+00:00"
    assert float(rows[1][1]) == pytest.approx(22.5)
    assert float(rows[1][2]) == pytest.approx(45.0)
    assert rows[1][-1] == "simulated"
    # Ensure no AQI or alert columns are injected into the sensor-history export.
    assert "indicative_aqi" not in rows[0]
    assert "alert_level" not in rows[0]


def test_prepare_csv_download_bytes_multiple_records_chronological_and_immutable():
    """Multiple out-of-order records export chronologically without mutating inputs."""
    records = [
        _make_record(timestamp="2026-01-01T12:05:00+00:00", pm25=30.0, pm10=60.0),
        _make_record(timestamp="2026-01-01T12:00:00+00:00", pm25=10.0, pm10=20.0),
        _make_record(timestamp="2026-01-01T12:02:00+00:00", pm25=20.0, pm10=40.0),
    ]
    snapshot = copy.deepcopy(records)

    raw_bytes = app.prepare_csv_download_bytes(records)
    assert records == snapshot
    assert raw_bytes is not None

    parsed = list(csv.DictReader(io.StringIO(raw_bytes.decode("utf-8"))))
    assert [row["timestamp"] for row in parsed] == [
        "2026-01-01T12:00:00+00:00",
        "2026-01-01T12:02:00+00:00",
        "2026-01-01T12:05:00+00:00",
    ]
    assert all(row["data_source"] == "simulated" for row in parsed)


def test_prepare_csv_download_bytes_rejects_invalid_records():
    """Invalid records raise ValueError instead of exporting corrupt or fabricated CSV."""
    bad_record = _make_record(data_source="real_sensor")
    with pytest.raises(ValueError, match="data_source"):
        app.prepare_csv_download_bytes([bad_record])
