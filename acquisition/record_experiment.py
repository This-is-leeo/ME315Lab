"""Record the existing ESP32 text stream to CSV; no firmware change required."""

import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path
import re
import sys
import time

FIELDS = ["elapsed_s", "esp32_ms", "received_utc"]
for channel in range(1, 5):
    FIELDS += [f"tc{channel}_c", f"tc{channel}_status"]
FIELDS += ["hx711_raw_counts", "hx711_zeroed_counts", "hx711_samples",
           "hx711_status", "tare_status"]


def parse_reading(line):
    """Return one complete sensor row, or None for startup/command/partial text."""
    parts = line.strip().split(" | ")
    if len(parts) < 6:
        return None
    stamp = re.fullmatch(r"(\d+) ms", parts[0])
    if not stamp:
        return None
    row = dict.fromkeys(FIELDS, "")
    row["esp32_ms"] = int(stamp[1])
    if row["esp32_ms"] > 0xFFFFFFFF:
        return None
    for channel in range(1, 5):
        match = re.fullmatch(
            rf"TC{channel}=(-?\d+(?:\.\d+)? C|OPEN|WIRING_ERROR(?:\(0x[0-9A-Fa-f]{{4}}\))?)",
            parts[channel],
        )
        if not match:
            return None
        value = match[1]
        if value.endswith(" C"):
            row[f"tc{channel}_c"] = float(value[:-2])
            row[f"tc{channel}_status"] = "OK"
        else:
            row[f"tc{channel}_status"] = value

    match = re.fullmatch(r"HX711 raw=(-?\d+)", parts[5])
    if match:
        if len(parts) != 8:
            return None
        row["hx711_raw_counts"] = int(match[1])
        zeroed = re.fullmatch(r"zeroed=(-?\d+) counts", parts[6])
        tare = re.fullmatch(r"tare=(NOT_SET|PENDING)", parts[6])
        samples = re.fullmatch(r"samples=(\d+)", parts[7])
        if not samples or int(samples[1]) == 0 or not (zeroed or tare):
            return None
        row["hx711_samples"] = int(samples[1])
        row["hx711_status"] = "OK"
        if zeroed:
            row["hx711_zeroed_counts"] = int(zeroed[1])
            row["tare_status"] = "SET"
        else:
            row["tare_status"] = tare[1]
    else:
        status = re.fullmatch(r"HX711=(NO_DATA|SATURATED) \([^\r\n]*\)", parts[5])
        if len(parts) != 6 or not status:
            return None
        row["hx711_status"] = status[1]
        row["tare_status"] = "UNKNOWN"
        if status[1] == "NO_DATA":
            row["hx711_samples"] = 0
    return row


def record(connection, destination, duration, startup_timeout=20, silence_timeout=10):
    """Flush every CSV row; stop after the requested window or on stream failure."""
    rows = 0
    started = None
    opened = time.monotonic()
    last_valid = opened
    first_stamp = None
    previous_stamp = None
    wrap_offset = 0
    buffer = b""
    # Exclusive creation prevents accidentally replacing a previous recording.
    with destination.open("x", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS)
        writer.writeheader()
        output.flush()
        try:
            while True:
                now = time.monotonic()
                if started is not None and now - started >= duration:
                    break
                if started is None and now - opened > startup_timeout:
                    raise RuntimeError("No sensor rows received. Check firmware, port and 9600 baud.")
                if started is not None and now - last_valid > silence_timeout:
                    raise RuntimeError("Sensor stream stopped for 10 seconds. Partial CSV retained.")
                chunk = connection.read(min(max(connection.in_waiting, 1), 4096))
                buffer += chunk
                if len(buffer) > 16384:
                    raise RuntimeError("Serial stream has no valid line endings. Check baud rate.")
                while b"\n" in buffer:
                    raw_line, buffer = buffer.split(b"\n", 1)
                    row = parse_reading(raw_line.decode("ascii", errors="replace"))
                    if row is None:
                        continue
                    now = time.monotonic()
                    stamp = row["esp32_ms"]
                    if previous_stamp is not None and stamp < previous_stamp:
                        if previous_stamp > 0xF0000000 and stamp < 0x0FFFFFFF:
                            wrap_offset += 1 << 32
                        else:
                            raise RuntimeError("ESP32 reset during recording. Partial CSV retained; start a new run.")
                    if started is None:
                        started = now
                        first_stamp = stamp
                        print("Recording started. Keep this terminal open; Ctrl+C stops early.", flush=True)
                    elapsed = (stamp + wrap_offset - first_stamp) / 1000.0
                    if elapsed >= duration or now - started >= duration:
                        return rows
                    previous_stamp = stamp
                    last_valid = now
                    row["elapsed_s"] = round(elapsed, 3)
                    row["received_utc"] = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
                    writer.writerow(row)
                    output.flush()
                    rows += 1
                    print(f"{elapsed:6.1f}/{duration:g} s | rows={rows} | "
                          + " ".join(f"TC{i}={row[f'tc{i}_c'] if row[f'tc{i}_c'] != '' else row[f'tc{i}_status']}" for i in range(1, 5))
                          + f" | HX711={row['hx711_status']}", flush=True)
        finally:
            print(f"Saved {rows} rows to {destination}", flush=True)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default="COM3", help="ESP32 serial port (default COM3)")
    parser.add_argument("--duration", type=float, default=300, help="Recording seconds (default 300)")
    parser.add_argument("--output", type=Path, help="New CSV path (never overwrites)")
    args = parser.parse_args()
    if not (0 < args.duration < float("inf")):
        parser.error("--duration must be a positive finite number")
    try:
        import serial
    except ImportError:
        parser.exit(1, "Install pyserial with: python -m pip install -r acquisition/requirements.txt\n")
    repo = Path(__file__).resolve().parents[1]
    destination = args.output or repo / "data" / "raw" / (
        "experiment_" + datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f") + ".csv")
    destination = destination.resolve()
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            raise FileExistsError(f"Refusing to overwrite {destination}")
        print(f"Opening {args.port} at 9600 baud. Close other serial monitors first.", flush=True)
        with serial.Serial(args.port, 9600, timeout=0.2) as connection:
            connection.reset_input_buffer()
            rows = record(connection, destination, args.duration)
        if rows == 0:
            raise RuntimeError("Recording contains no measurements.")
    except KeyboardInterrupt:
        print("Stopped early. The partial CSV is saved.")
        return 130
    except (OSError, RuntimeError, serial.SerialException) as error:
        print(f"Recording failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
