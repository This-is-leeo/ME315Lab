# Record first; plot later

These are two separate operations. The existing ESP32 firmware stays unchanged.
The recorder reads its current text output and saves CSV. MATLAB later reads
that CSV; it does not connect to the ESP32 or start an experiment.

## 1. Record five minutes

Upload `firmware/experiment` if it is not already running, then close the
PlatformIO Serial Monitor and any other program using the ESP32 serial port.

Open a PowerShell terminal at the repository root (`ME315Lab`) and run:

```powershell
& "$env:USERPROFILE\.platformio\penv\Scripts\python.exe" .\acquisition\record_experiment.py --port COM3
```

This uses PlatformIO's Python, which already has pyserial on this computer.
COM3 is the last confirmed ESP32 port. If it changes, replace COM3 in the command.
On another computer, use Python 3.9+ and install the dependency first:

```powershell
python -m pip install -r acquisition/requirements.txt
python acquisition/record_experiment.py --port COM3
```

The recorder waits up to 20 seconds for a complete sensor row, then records
for 300 seconds at the firmware's existing one-row-per-second rate. It prints
progress and the CSV path, normally `data/raw/experiment_DATE_TIME.csv`.
Approximately 300 rows span times 0 through 299 seconds; a five-minute capture
window does not require a measurement exactly at the 300-second endpoint.
Opening the serial connection may reset the ESP32; acquisition starts with its
first complete measurement row. Start the experiment when "Recording started"
appears. The script does not operate a heater or apply force.

Ctrl+C saves a partial recording and closes the serial port. Every row is flushed
to disk as it arrives. A disconnected/stalled stream or ESP32 reset stops the run
with an error and retains earlier rows. Do not interpret a partial run as a full
five-minute test. No existing CSV is overwritten.

For a shorter connection check, use `--duration 10`. An optional `--output PATH`
selects a new filename. Paths are resolved from your current working directory.

## 2. Plot the saved CSV in MATLAB

Open `analysis/plot_experiment.m` in MATLAB and press Run. Choose your CSV when
prompted. MATLAB plots four temperatures versus elapsed minutes, with the load
cell on a separate panel. It also saves a PNG to `results/experiment_plots/`.
Requires MATLAB R2020a or newer with no additional toolboxes.

You can alternatively change MATLAB's current folder to `analysis` and call:

```matlab
[data, fig] = plot_experiment;
```

The CSV retains individual sensor status fields. Invalid values are blank in
the CSV and plotted as gaps. `elapsed_s` comes from the ESP32 timestamp relative
to the first recorded row; `received_utc` is the computer's receive time.
HX711 values are counts, not newtons or kilograms. No force calibration or
automatic tare is applied. Opening the port may clear any previous firmware
tare. The original acquisition file is not edited by the plotting function.

## References

- [pyserial serial communication](https://pyserial.readthedocs.io/en/latest/shortintro.html)
- [MATLAB readtable](https://www.mathworks.com/help/matlab/ref/readtable.html)

## Optional: watch and record live for three minutes

`live_experiment.m` is a separate live-view tool; the original record-first and
plot-later tools above remain available. No ESP32 firmware update is needed.
Requires MATLAB R2021a or newer, with no additional toolboxes.

1. Close the PlatformIO Serial Monitor and any other recorder using COM3.
2. In MATLAB, set Current Folder to this `acquisition` folder.
3. Enter:

```matlab
[csvFile, fig] = live_experiment("COM3", 180, "experiment");
```

Four colored temperature traces and a separate HX711 raw-count trace update
as readings arrive (about once a second). The horizontal axis covers 0-3 minutes.
The timer begins at the first complete sensor row; the run stops automatically
after 180 seconds by default. You can press Stop and save, or close the figure, to stop early.
Closing during a run stops collection and leaves the saved graph visible; close
it again after collection finishes to dismiss it. Ctrl+C preserves earlier CSV
rows and releases the port, but may skip the final PNG export.

Replace `experiment` with a descriptive run label, for example
`brass_1A_no_applied_load`. It is a test label only: the software does not
set heater current or verify the applied load. All new live-run outputs are
saved together, grouped by test name:

```text
results/
  live result/
    brass_1A_no_applied_load/
      YYYYMMDD_HHMMSS_mmm/
        data.csv
        graph.png
        run_notes.json
```

Each invocation creates a fresh timestamped run folder, even when the test name
is reused. Test names are converted to safe folder names (spaces and punctuation
become underscores). Earlier recordings in other folders are left in place.

Sensor errors appear as gaps, and time gaps longer than 1.5 seconds are shown
as breaks in the traces. A missing HX711 does not prevent temperatures from
being plotted. The load trace is in ADC counts until force calibration is done.
Opening COM3 may reset the ESP32 and clear its tare. Do not run the Python
recorder and this MATLAB tool against the same port simultaneously.

The optional ReplayFile argument is for offline verification only and produces
files marked OFFLINE_REPLAY; it does not collect hardware measurements.

- [MATLAB animatedline](https://www.mathworks.com/help/matlab/ref/animatedline.html)
