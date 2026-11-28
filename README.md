# Nordic nPM1300 PMIC + ESP32 Project Workspace

Organized workspace containing ESP32 Arduino firmware, a Python desktop control GUI, official Nordic datasheets, hardware wiring diagrams, and configuration notes.

---

## Folder Structure

```text
NPM1300/
├── README.md
├── firmware/
│   ├── esp32_simple_onoff/
│   │   └── esp32_simple_onoff.ino       # Standalone 2s-ON / 3s-OFF + Auto-Charging test
│   └── esp32_npm1300_demo/
│       └── esp32_npm1300_demo.ino       # Full-feature firmware (GUI + EK button controls)
├── python_gui/
│   └── npm1300_gui.py                   # Desktop Python Workstation GUI (Tkinter + PySerial)
├── documents/
│   ├── WORKING_CONFIG_NOTES.md          # Tested wiring, jumpers, & 2s-ON/3s-OFF notes
│   ├── NPM1300_COMPLETE_GUIDE.md        # All nPM1300 features explained with examples
│   ├── datasheets/
│   │   ├── nPM1300_PS_v1.3.pdf          # Nordic nPM1300 Product Specification v1.3
│   │   └── nPM1300_EK_User_Guide_v1.1.0.pdf
│   └── images/
│       ├── npm1300_ek_real_board.jpg
│       ├── npm1300_ek_real_annotated.jpg
│       ├── npm1300_esp32_wiring_guide.jpg
│       ├── npm1300_esp32_power_state_flowchart.jpg
│       └── npm1300_esp32_ble_block_diagram.jpg
└── configs/
    ├── zephyr/
    │   └── config.overlay               # Zephyr Devicetree overlay for nPM1300
    └── material_request_portal/
        └── index.html
```

---

## Quick Start

1. **Simple Standalone Power Button + Charging Test:**
   * Open [esp32_simple_onoff.ino](./firmware/esp32_simple_onoff/esp32_simple_onoff.ino) in Arduino IDE and flash to ESP32.
   * Follow the wiring & jumper guide in [WORKING_CONFIG_NOTES.md](./documents/WORKING_CONFIG_NOTES.md).

2. **Full Workstation GUI + All nPM1300 Features:**
   * Flash [esp32_npm1300_demo.ino](./firmware/esp32_npm1300_demo/esp32_npm1300_demo.ino) to ESP32.
   * Run the Python GUI:
     ```powershell
     pip install pyserial
     python python_gui/npm1300_gui.py
     ```
   * Read [NPM1300_COMPLETE_GUIDE.md](./documents/NPM1300_COMPLETE_GUIDE.md) for feature explanations and serial commands.
