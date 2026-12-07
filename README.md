# Modbus TCP Server Lab

A local Modbus TCP test server for Windows with a Tkinter control panel. It provides 100 addresses for each Modbus data table and refreshes the displayed values every 0.5 seconds.

## Features

- Modbus TCP server with configurable host and port; defaults to `127.0.0.1:5020`.
- Unit ID `1`.
- Coils and Discrete Inputs can be toggled in the GUI.
- Holding Registers and Input Registers can be adjusted with a slider or by typing a value. Press **Enter** or leave the value field to apply a typed value.
- Holding Registers also support direct 16-bit binary output with bit checkboxes.
- Register values are shown in decimal, hexadecimal, and 16-bit binary formats.
- The GUI displays addresses `1–100` and translates them to the zero-based offsets used by the Modbus protocol.

## Run from Python

Requirements: Windows and Python 3.10 or later. PyModbus 3.11.x is required.

Open PowerShell in the project folder and run:

```powershell
python -m pip install --force-reinstall -r requirements.txt
python .\modbus_gui.py
```

Click **Start Server**. The status indicator shows the listening address when the server is running.

## Connect with ModScan

Configure ModScan to use **Modbus TCP/IP** with:

| Setting | Value |
|---|---|
| IP / Host | `127.0.0.1` |
| Port | `5020` |
| Device ID / Unit ID | `1` |
| Address | `0001` |
| Length | `10` |

Choose the point type for the data table you want to read. For example, use `03: HOLDING REGISTER` to read Holding Registers. In ModScan, address `0001` commonly corresponds to reference `40001`. Modbus protocol addresses themselves are zero-based, so GUI address `1` maps to protocol offset `0`.

## Data Tables

| Data table | Function codes | Common ModScan reference | GUI control |
|---|---|---|---|
| Coils | 01 / 05 / 15 | `00001` onward | ON/OFF toggle |
| Discrete Inputs | 02 | `10001` onward | GUI simulation toggle; read-only over Modbus |
| Holding Registers | 03 / 06 / 16 | `40001` onward | Slider, typed value, or 16-bit checkboxes |
| Input Registers | 04 | `30001` onward | GUI simulation slider or typed value; read-only over Modbus |

Registers accept values from `0` to `65535`. The 16-bit binary checkboxes are available on the Holding Registers tab. Checking or unchecking a bit writes the updated register value immediately.

## Build a Windows Executable

Activate the Python environment that contains PyModbus 3.11.x. For example, with Anaconda:

```powershell
conda activate SCADA
```

Then, from the project folder, install PyInstaller and build the executable:

```powershell
python -m pip install pyinstaller
python -m pip install --force-reinstall -r requirements.txt
python -m PyInstaller --clean --onefile --windowed --name ModbusServerLab --collect-all pymodbus .\modbus_gui.py
```

The executable is created at:

```text
dist\ModbusServerLab.exe
```

The project also includes a prebuilt English executable in the `dist` folder.

## Network Access

By default, the server listens only on the local computer. To accept connections from other computers, set the GUI Host field to `0.0.0.0` and allow the selected TCP port through Windows Firewall.

## Troubleshooting

- If Python reports that `modbus_gui.py` cannot be found, use PowerShell's `Set-Location` to switch to the project folder before running the commands.
- If the server cannot start, make sure the selected port is not already in use. Port `5020` is used by default.
- If PyModbus is missing or has an incompatible version, run `python -m pip install --force-reinstall -r requirements.txt` in the same Python environment used to run or build the application.
# ModbusServerLab
Set up the PC as a local Modbus server
