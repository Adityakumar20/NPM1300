# nPM1300-EK + ESP32 Working Configuration Notes

Yeh document aapki currently tested & working **nPM1300-EK + ESP32** hardware wiring, jumper settings, register configuration, aur `2s ON / 3s OFF` + Auto-Charging setup ko record karta hai taaki future me kabhi bhi directly reuse kiya ja sake.

---

## 1. Hardware Wiring (`nPM1300-EK` ↔ `ESP32`)

![Real nPM1300-EK Board Connections & Jumpers](./images/npm1300_ek_real_annotated.jpg)

![nPM1300-EK to ESP32 Wiring & Jumper Guide](./images/npm1300_esp32_wiring_guide.jpg)

| nPM1300-EK Pin / Header | ESP32 Pin | Purpose |
| :--- | :--- | :--- |
| **`P11` Pin 1 (`SDA`)** | **`GPIO 21`** | I2C Data (`0x6B`, `100 kHz`) |
| **`P11` Pin 2 (`SCL`)** | **`GPIO 22`** | I2C Clock |
| **`P11` Pin 3 (`VDDIO`)** | **`3.3V`** | Logic level reference (min `1.7 V`) |
| **`P11` Pin 4 (`GND`)** | **`GND`** | Common Ground |
| **`P5` (`BUCK2` `VOUT2`)** | **`3V3`** | Powering ESP32 directly from PMIC (`3.0 V` startup → `3.3 V` SW) |

> **Flashing Safety Rule:** ESP32 me code upload karte waqt **`P5 VOUT2 ↔ ESP32 3V3`** wire nikal kar ESP32 USB se flash karein. Standalone testing ke waqt **ESP32 ka USB cable nikal dein** aur `P5 VOUT2 → ESP32 3V3` laga dein.

---

## 2. nPM1300-EK Board Jumper Checklist

| Header | Required Setting | Reason |
| :--- | :--- | :--- |
| **`P18` (`VDDIO REF`)** | **REMOVED (Open)** | `VDDIO` `P11` ke through `ESP32 3.3V` se aa raha hai; `P18` laga rehne par `VOUT2` (`3.0V`) aur `3.3V` short honge |
| **`J4` (`nPM CONTROLLER`)** | **UNPLUGGED** | Onboard nRF5340 controller I2C bus par conflict na kare |
| **`P1` (`BATTERY`)** | **Jumper on Pin 1–2 (`VBATIN ↔ VBAT`)** | Battery (`J1` ya `P1` Pin 3/5) ko PMIC se connect rakhne ke liye |
| **`P14` (`BUCK2 STARTUP`)** | **Jumper on Pin 1–2 (`RSET2 ↔ VSET2`)** | Startup par `VOUT2 = 3.0 V` milta hai jo ESP32 ko turant boot karne ke liye zaroori hai |
| **`P13` (`BUCK1 STARTUP`)** | **Jumper on Pin 1–2 (`RSET1 ↔ VSET1`)** | Startup default `1.8 V` (SW me `3.3 V` override hota hai) |
| **`P17` (`LEDs` 2x3)** | **All 3 Jumpers ON** | `LD1` (Red Error), `LD2` (Green Charging), `LD3` (Amber Host/Active) |
| **`J3` (`USB PMIC`)** | **Plugged = Charge / Unplugged = Ship Mode** | `5V` USB-C charging input |
| **`P15` / `P16` (For `LDSW`/`LDO`)** | `P15` 1–2 / 3–4 ON, 5–8 OFF; `P16` OFF (LS) / ON (LDO) | Jab `P8 OUT1/OUT2` se sensors/main circuit switch karna ho |

---

## 3. Working Firmware Configuration ([esp32_simple_onoff.ino](../firmware/esp32_simple_onoff/esp32_simple_onoff.ino))

### A. Power & Buck Settings
* **`BUCK1NORMVOUT` (`0x0408`) = `23`** → `3.3 V`
* **`BUCK2NORMVOUT` (`0x040A`) = `23`** → `3.3 V`
* **`BUCKSWCTRLSEL` (`0x040F`) = `0x03`** → Software register control active
* **`BUCKCTRL0` (`0x0415`) = `0x0C`** → `BUCK1` & `BUCK2` active pull-down ON (OFF hone par fast `0 V` drop)

### B. Single-Button Power Control (`SW1` / `SHPHLD`)

![nPM1300 + ESP32 Power Button & USB Charging State Flow](./images/npm1300_esp32_power_state_flowchart.jpg)

* **Hardware Wake Time (`SHPHLDCONFIG = 0x06`):** `1008 ms`
* **Software ON Confirm (`ON_CONFIRM_MS = 750 ms`):** Total **`~2 seconds` hold** to turn ON
  * Agar `< 2s` me chhod diya → turant wapas Ship Mode (`0 V`)
  * `~2s` poora hote hi Amber `LD3` + ESP32 Blue LED ON
* **Software OFF Hold (`OFF_HOLD_MS = 3000 ms`):** **`3 seconds` hold** to turn OFF
  * **Battery Only (`J3` unplugged):** True **`0 V` Ship Mode** (`~370 nA`)
  * **`J3` USB Plugged In:** **Charging Standby** (`BUCK1`, Amber `LD3`, ESP32 LED OFF; **Battery Charging + Green `LD2 CHG` LED ON**). `J3` nikalte hi automatically `0 V` Ship Mode me chala jaata hai, ya `SW1` `2s` hold se wapas Active Mode me aata hai.
* **USB Wake Guard:** Agar device `0 V` Ship Mode me ho aur `J3` USB lagaya jaye (`fromShip && vbusAtBoot`), toh code `SW1` hold check skip karke directly **Charging Standby** me jaata hai (hang nahi hota).

### C. Battery Charger Settings (Safe 200 mA / 4.20 V)
* **Order Rule:** Settings likhne se pehle `BCHGENABLECLR (0x0305) = 0x03` call karna zaroori hai.
* **`VBUSINILIM0` (`0x0201`) = `10`** (`1000 mA`) + strobe **`TASKUPDATEILIMSW` (`0x0200`) = `0x01`**
* **`BCHGVTERM` (`0x030C`) = `0x08`**, **`BCHGVTERMR` (`0x030D`) = `0x08`** (`4.20 V`)
* **`BCHGISETMSB` (`0x0308`) = `50`**, **`BCHGISETLSB` (`0x0309`) = `0`** (`200 mA`)
* **`ADCNTCRSEL` (`0x050A`) = `0x00`** (`Hi-Z`), **`BCHGDISABLESET` (`0x0306`) = `0x06`** (NTC bypass), **`BCHGDISABLECLR` (`0x0307`) = `0x01`** (Auto-recharge ON)
* **`BCHGVBATLOWCHARGE` (`0x0350`) = `0x01`**
* Clear errors & events: `TASKCLRERRLOG (0x0E00)`, `TASKRELEASEERR (0x0300)`, `TASKCLEARCHGERR (0x0301)`, `TASKCLEARSAFETYTIMER (0x0302)`, `EVENTSBCHARGER0CLR (0x0007)`, `EVENTSBCHARGER1CLR (0x000B)`
* Enable: **`BCHGENABLESET` (`0x0304`) = `0x03`**
* LEDs: **`LEDDRV0MODESEL` = `0`** (Error), **`LEDDRV1MODESEL` = `1`** (Charging), **`LEDDRV2MODESEL` = `2`** (Host)

---

## 4. Serial Diagnostic Quick Decoder (`115200` Baud)

```text
DIAG | VBUS=5.11V (stat=0x21) | VBAT=4.22V | CHG_EN=3 | CHG_STAT=0x11 | ERR=0x0 | NTC=0x0
```

* **`VBUSINSTATUS` (`stat`):** Bit 0 (`0x01`) = `VBUS Present` (`0x21` means VBUS present + VBUSOUT active)
* **`CHG_STAT` (`BCHGCHARGESTATUS`):**
  * `0x02` = Completed (Full)
  * `0x04` = Trickle Charging
  * `0x08` = Constant Current (CC) Charging
  * `0x10` / `0x11` = Constant Voltage (CV) Charging
* **`ERR`:** `0x0` = No Fault

---

## 5. Project Files Map

* **Simple ON/OFF + Auto-Charge Test:** [esp32_simple_onoff.ino](../firmware/esp32_simple_onoff/esp32_simple_onoff.ino)
* **Full-Feature ESP32 Firmware (GUI + Buttons):** [esp32_npm1300_demo.ino](../firmware/esp32_npm1300_demo/esp32_npm1300_demo.ino)
* **Desktop Python Workstation GUI:** [npm1300_gui.py](../python_gui/npm1300_gui.py)
* **Complete Features Guide:** [NPM1300_COMPLETE_GUIDE.md](./NPM1300_COMPLETE_GUIDE.md)
* **Wearable ECG/SpO2/BLE Block Diagram:** [npm1300_esp32_ble_block_diagram.jpg](./images/npm1300_esp32_ble_block_diagram.jpg)
