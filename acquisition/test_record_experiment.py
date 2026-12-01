"""Offline checks: no COM port is opened and no experiment is started."""
import contextlib
import csv
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from record_experiment import parse_reading, record


def sample(stamp=1000, tc1="24.25 C", hx="HX711 raw=-123 | tare=NOT_SET | samples=10"):
    return (f"{stamp} ms | TC1={tc1} | TC2=25.00 C | TC3=26.00 C | TC4=27.00 C | {hx}")


class FakeSerial:
    def __init__(self, lines, interrupt=False):
        self.lines = iter(lines)
        self.interrupt = interrupt

    @property
    def in_waiting(self):
        return 4096

    def read(self, size):
        try:
            return next(self.lines)
        except StopIteration:
            if self.interrupt:
                raise KeyboardInterrupt
            return b""


class RecordingTests(unittest.TestCase):
    def test_statuses_do_not_become_zero_measurements(self):
        row = parse_reading(sample(tc1="WIRING_ERROR(0xFFFF)",
            hx="HX711=NO_DATA (check power/DT/SCK)"))
        self.assertEqual(row["tc1_c"], "")
        self.assertEqual(row["tc1_status"], "WIRING_ERROR(0xFFFF)")
        self.assertEqual(row["hx711_raw_counts"], "")
        self.assertEqual(row["hx711_status"], "NO_DATA")
        self.assertEqual(row["hx711_samples"], 0)
        saturated = parse_reading(sample(tc1="OPEN",
            hx="HX711=SATURATED (check wiring/excitation/load)"))
        self.assertEqual(saturated["tc1_c"], "")
        self.assertEqual(saturated["hx711_raw_counts"], "")

    def test_negative_counts_and_tare(self):
        row = parse_reading(sample(tc1="0.00 C",
            hx="HX711 raw=-123 | zeroed=-456 counts | samples=11"))
        self.assertEqual(row["tc1_c"], 0.0)
        self.assertEqual(row["hx711_zeroed_counts"], -456)
        self.assertEqual(row["tare_status"], "SET")

    def test_skip_startup_and_truncated_records(self):
        self.assertIsNone(parse_reading("Tare complete."))
        self.assertIsNone(parse_reading(sample()[:-4]))
        self.assertIsNone(parse_reading(sample().replace("TC2=", "TC3=")))

    def test_five_minute_window_and_split_serial_line(self):
        lines = [sample(1000 + i * 1000).encode() + b"\r\n" for i in range(301)]
        lines[:1] = [lines[0][:30], lines[0][30:]]
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / "run.csv"
            # Device timestamps advance five minutes without sleeping or hardware.
            with patch("record_experiment.time.monotonic", return_value=1), contextlib.redirect_stdout(io.StringIO()):
                count = record(FakeSerial(lines), destination, 300)
            with destination.open(newline="") as source:
                rows = list(csv.DictReader(source))
            self.assertEqual(count, 300)
            self.assertEqual(len(rows), 300)
            self.assertEqual(float(rows[0]["elapsed_s"]), 0)
            self.assertEqual(float(rows[-1]["elapsed_s"]), 299)

    def test_reset_preserves_earlier_rows(self):
        lines = [(sample(stamp) + "\n").encode() for stamp in (5000, 6000, 1000)]
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / "run.csv"
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(RuntimeError, "reset"):
                record(FakeSerial(lines), destination, 300)
            with destination.open(newline="") as source:
                self.assertEqual(len(list(csv.DictReader(source))), 2)

    def test_ctrl_c_preserves_partial_csv(self):
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / "run.csv"
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(KeyboardInterrupt):
                record(FakeSerial([(sample() + "\n").encode()], interrupt=True), destination, 300)
            with destination.open(newline="") as source:
                self.assertEqual(len(list(csv.DictReader(source))), 1)

    def test_never_overwrites_previous_run(self):
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / "run.csv"
            destination.write_text("original")
            with self.assertRaises(FileExistsError):
                record(FakeSerial([]), destination, 300)
            self.assertEqual(destination.read_text(), "original")


if __name__ == "__main__":
    unittest.main()
