# MAX6675 thermocouple test

Standalone PlatformIO project for a MAX6675 module, K-type thermocouple,
and standard original ESP32 / ESP32S USB development board.
For an ESP32-S3, ESP32-C3, or bare ESP32 module, adjust the board configuration
and wiring for that hardware first.

## Wiring

Disconnect USB power before wiring. Use the GPIO labels, not header positions.

| MAX6675 module | ESP32 |
| --- | --- |
| VCC | 3V3 |
| GND | GND |
| SCK / CLK | GPIO18 |
| CS | GPIO23 |
| SO / DO | GPIO19 |

Connect the K-type probe to the module's T+ and T- terminals according to its
polarity markings; wire colors vary by standard. No MOSI wire is required.
Power the module from 3.3V for direct ESP32 signal connections. Do not connect
a 5V-powered module's data output directly to the ESP32.

## Build and run

1. Install VS Code and its PlatformIO IDE extension.
2. Clone or copy this folder, including platformio.ini and src/main.cpp.
3. In PlatformIO, choose Open Project and select this max6675 folder.
4. Connect the ESP32 using a USB data cable.
5. Select Build, then Upload, then Serial Monitor (9600 baud).
6. Press the board's reset/EN button if you missed the startup message.

Or, from a terminal with PlatformIO available, inside this folder:

```sh
pio run
pio run --target upload
pio device monitor --baud 9600
```

PlatformIO installs the pinned ESP32 platform and its declared toolchain and
framework dependencies. The sensor code needs no additional library. Internet
access is needed for the initial dependency downloads. Build output and local
editor settings are excluded from Git. If multiple boards are connected, select
the correct port in PlatformIO or supply the local port with --upload-port.

## Expected result

One reading per second, for example:

```text
Temperature: 24.25 C | 75.65 F
```

Warm only the probe tip with your fingers; the reading should rise. Disconnect
the probe to check the open-probe error, then reconnect it. Keep the MAX6675
board away from the heated tip and other heat sources.

The converter measures 0 to 1023.75 C in 0.25 C steps. Resolution is not accuracy,
and the actual probe's temperature rating may be much lower than the converter's.
It cannot measure below-zero temperatures.

If readings fall when the tip is warmed, check probe polarity. If readings are
always zero, check power, common ground and SO wiring: a disconnected or stuck-low
data line can look like a valid zero reading. The frame check does not detect
every wiring fault. For upload connection problems, try holding BOOT while the
uploader connects, then release it.

## Reuse later

beginThermocouple() initializes the pins. readThermocouple() returns a
ThermocoupleReading containing status, celsius and the raw frame. Check status
before using celsius. These functions and types can later move into their own
header/source files. Keep at least 250 ms between reads, including the first
read after initialization, so conversion can finish while CS stays high.

## References

- [MAX6675 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/max6675.pdf)
- [PlatformIO ESP32 Dev Module](https://docs.platformio.org/en/stable/boards/espressif32/esp32dev.html)
