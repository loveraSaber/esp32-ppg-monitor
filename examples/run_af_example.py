"""Run a public AF-labeled fingertip PPG sample through the local API."""

import sys
from pathlib import Path

import numpy as np
from scipy.io import loadmat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.api import analyze  # noqa: E402
from backend.schemas import AnalysisRequest, PpgSample  # noqa: E402


def main() -> None:
    path = Path(__file__).with_name("MIMIC_PERform_1_min_AF.mat")
    if not path.exists():
        raise SystemExit(f"缺少示例文件：{path}\n下载地址见 examples/README.md")

    record = loadmat(path, simplify_cells=True)["data"]
    source = np.asarray(record["ppg"]["v"], dtype=np.float64)
    source_fs = float(record["ppg"]["fs"])
    print(f"原始标签 af_status={record['fix']['af_status']}，PPG 采样率 {source_fs:g} Hz")

    # Both signs are shown as a sensitivity check. Their model outputs do not
    # establish which sign matches the physical sensor or training data.
    # Counts are simulated and are not board readings.
    source_t = np.arange(len(source)) / source_fs
    for start_s in (0, 25):
        sample_t = start_s + np.arange(626) / 25
        ppg = np.interp(sample_t, source_t, source)
        for sign, label in ((1, "原方向"), (-1, "反方向")):
            ir = np.rint(100_000 + sign * 20_000 * (ppg - np.median(ppg))).astype(int)
            samples = [
                PpgSample(uptime_ms=int(i * 40), ir=int(value))
                for i, value in enumerate(ir)
            ]
            result = analyze(AnalysisRequest(samples=samples))
            print(f"{start_s:02d}–{start_s + 25:02d} 秒，{label}：{result.model_dump_json()}")


if __name__ == "__main__":
    main()
