"""Print a short summary of live ESP32-C3 JSON readings."""

import json
import sys
import time

import serial


def main() -> None:
    port = sys.argv[1] if len(sys.argv) > 1 else "COM9"
    rows = []
    with serial.Serial(port, 115200, timeout=0.5) as device:
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline and len(rows) < 150:
            line = device.readline()
            try:
                row = json.loads(line)
            except (UnicodeDecodeError, ValueError):
                continue
            if row.get("sensor_ok") and row.get("sample_id", 0) > 0:
                rows.append(row)
    if not rows:
        print("No sensor samples received")
        return
    first, last = rows[0], rows[-1]
    print("rows:", len(rows), "protocol:", last.get("continuity_protocol"))
    print("sample_id:", first["sample_id"], "->", last["sample_id"])
    print("uptime_ms:", first["uptime_ms"], "->", last["uptime_ms"])
    duration = (last["uptime_ms"] - first["uptime_ms"]) / 1000
    print("observed_rate_hz:", round((len(rows) - 1) / duration, 2) if duration > 0 else "unknown")
    print("software_overrun_total:", first.get("software_overrun_total"), "->", last.get("software_overrun_total"))
    for row in rows[:6]:
        print({key: row.get(key) for key in ("sample_id", "uptime_ms", "finger", "ir", "software_overrun_total")})


if __name__ == "__main__":
    main()
