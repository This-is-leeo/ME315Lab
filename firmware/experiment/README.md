# Four thermocouples and one load cell: combined hardware test

Open this `firmware/experiment` folder in VS Code with PlatformIO IDE.
The target is a standard original ESP32 / ESP32S USB development board
(`esp32dev`), not an ESP32-S3 or C3. Platform and HX711 library versions are
pinned in platformio.ini so the project can be cloned on another computer.

## Wiring (disconnect power first)

Use printed GPIO numbers, not physical header positions.

| Connection | ESP32 |
| --- | --- |
| All four MAX6675 VCC | 3V3 |
| All four MAX6675 GND | GND |
| All four MAX6675 SCK | GPIO17 / TX2 |
| All four MAX6675 SO / DO | GPIO16 / RX2 |
| TC1 MAX6675 CS | GPIO25 |
| TC2 MAX6675 CS | GPIO26 |
| TC3 MAX6675 CS | GPIO27 |
| TC4 MAX6675 CS | GPIO14 |
| HX711 VCC | 3V3 |
| HX711 GND | GND |
| HX711 DT / DOUT | GPIO32 |
| HX711 SCK | GPIO33 |

Each K-type probe goes to T+ / T- on its own MAX6675, matching probe polarity.
The four CS pins are consecutive on the left header of the referenced board:
GPIO25, GPIO26, GPIO27, GPIO14, counting top to bottom with USB at the bottom.
Label their corresponding probe/module pairs TC1, TC2, TC3, TC4 in that order.
GPIO17 and GPIO16 are adjacent on the right header of the ESP32-WROOM board
shown in the wiring reference. Do not use this assignment on a module that
reserves these pins for PSRAM (for example, some ESP32-WROVER boards).
If you still have fifth/sixth MAX6675 modules, disconnect their SO wires from
this shared bus for this four-channel test. The firmware only manages four CS
pins. Optional 10k resistors from each CS to 3V3 hold them deselected during reset.

The PM25 load-cell certificate identifies:

| Load-cell wire | HX711 |
| --- | --- |
| Red: excitation + | E+ |
| Black: excitation - | E- |
| Green: signal + | A+ |
| White: signal - | A- |

Leave B+ and B- unused. Keep the yellow wire insulated and disconnected until
its identity as shield is confirmed; the certificate specifies a bare shield.

The single-VCC HX711 is powered from 3.3V here for direct ESP32 signal
compatibility. This is a preliminary response test: the load-cell certificate
specifies 5-12V excitation, which this wiring does not meet. Do not assume rated
accuracy. Do not change the HX711 to 5V with DT still directly connected to the
ESP32, or feed 12V into the HX711. Final excitation/logic wiring needs separate
verification before calibrated measurements.

## Run

1. Open this folder, containing platformio.ini, in PlatformIO.
2. Connect the ESP32 with a USB data cable.
3. Select PlatformIO Upload, then Serial Monitor. Monitor speed is 9600 baud;
   upload speed is 57600 baud. Do not use Code Runner's Run Code button.
4. One line per second reports TC1-TC4 in C and the HX711's average raw ADC
   counts over that reporting interval. Values are sampled sequentially, not
   at one identical instant. HX711 samples are collected continuously without
   waiting when the device is not ready, so an absent HX711 does not stop TC output.
5. Warm each probe tip in turn to identify the channels. Apply a small, stable
   compressive load using an appropriate fixture and check whether raw counts
   change. Counts are not kilograms or newtons; force calibration is still needed.
6. Optionally send `t` in the PlatformIO terminal to zero the current load.
   Tare averages the next ten valid samples with a 3-second timeout. Remove the
   applied test load before taring if you want that load to register afterward.
   No tare happens automatically. The tare is not saved across resets.

Example (illustrative only):

```text
1000 ms | TC1=24.25 C | TC2=24.50 C | TC3=24.00 C | TC4=24.25 C | HX711 raw=123456 | tare=NOT_SET | samples=6
```

`OPEN` means a disconnected probe; `WIRING_ERROR` means an invalid MAX6675
frame; the hexadecimal frame is printed to help diagnose the connection.
A repeated 0xFFFF suggests the data line is staying high (for example, a
disconnected SO wire or an unselected/unpowered converter), but does not identify
a unique fault. `NO_DATA` means the HX711 did not produce a sample during the interval;
`SATURATED` means at least one sample hit an ADC limit. These checks cannot
detect every wiring fault, and valid ADC counts do not prove a working load cell.

For a local COM port, use PlatformIO's device list or Windows Device Manager.
COM numbers vary by computer, so they are deliberately not hardcoded in Git.
If automatic port selection fails, in a PlatformIO terminal use:

```sh
pio device list
pio run --target upload --upload-port COMx
pio device monitor --port COMx --baud 9600
```

Replace COMx with your actual port. Close other serial monitors before upload.

## References

- [MAX6675 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/max6675.pdf)
- [HX711 library](https://github.com/bogde/HX711/tree/0.7.5)
- [HX711 datasheet](https://cdn.sparkfun.com/datasheets/Sensors/ForceFlex/hx711_english.pdf)
