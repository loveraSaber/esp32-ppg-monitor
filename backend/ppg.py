import numpy as np
from scipy.signal import butter, sosfiltfilt
from backend.schemas import PpgSample

def prepare_ppg(samples: list[PpgSample]) -> tuple[np.ndarray, float, int]:
    """Validate 25 s of IR samples, then build DeepBeat's 800x1 input."""
    for field in ("sample_id", "software_overrun_total"):
        sequence = [getattr(row, field) for row in samples]
        if any(value is not None for value in sequence):
            if any(value is None or value < 0 for value in sequence):
                raise ValueError(f"{field} 缺失或无效，无法核对样本连续性")
            if field == "sample_id" and any(b != a + 1 for a, b in zip(sequence, sequence[1:])):
                raise ValueError("样本编号不连续，请重新采集")
            if field != "sample_id" and any(value != sequence[0] for value in sequence[1:]):
                raise ValueError("采集期间发生库内样本覆盖，请重新采集")
    observed_times = np.asarray([row.uptime_ms for row in samples], dtype=np.float64)
    values = np.asarray([row.ir for row in samples], dtype=np.float64)
    if not np.isfinite(observed_times).all() or not np.isfinite(values).all():
        raise ValueError("样本包含无效数字")
    if np.any(np.diff(observed_times) < 0):
        raise ValueError("板端时间倒退，请重新采集")
    # For live sensor packets, sample_id is a stronger continuity signal than
    # millis() captured during FIFO processing and serial output. The sensor
    # is configured for 100 Hz with 4x FIFO averaging: nominally 25 Hz.
    has_sample_ids = samples[0].sample_id is not None
    times = np.arange(len(samples), dtype=np.float64) * 40 if has_sample_ids else observed_times
    gaps = np.diff(times)
    duration = times[-1] - times[0]
    if not 24500 <= duration <= 25500 or np.any(gaps <= 0) or np.max(gaps) > 120:
        raise ValueError("采样不连续，请保持手指稳定后重新采集")
    if np.any(values >= 262143):
        raise ValueError("红外信号触顶，请减轻手指压力后重新采集")
    if np.ptp(values) < 100:
        raise ValueError("PPG 波形起伏太小，无法判断")
    grid = np.linspace(times[0], times[-1], 800)
    signal = np.interp(grid, times, values)
    sos = butter(2, [0.5, 8.0], btype="bandpass", fs=32, output="sos")
    signal = -sosfiltfilt(sos, signal)
    span = float(np.ptp(signal))
    if span < 1:
        raise ValueError("滤波后信号过弱，无法判断")
    signal = (signal - np.min(signal)) / span
    sampling_hz = round(1000 * (len(samples) - 1) / duration, 1)
    return signal.astype(np.float32).reshape(1, 800, 1), sampling_hz, int(np.ptp(values))
