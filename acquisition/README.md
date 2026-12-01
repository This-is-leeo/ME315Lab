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
