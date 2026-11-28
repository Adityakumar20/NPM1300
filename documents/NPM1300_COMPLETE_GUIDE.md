# Nordic nPM1300 PMIC — Complete Features Guide (Easy Explanation + Examples)

Ye document **Nordic nPM1300 Power Management IC (PMIC)** ke har feature ko simple aur practical tareeke se samjhata hai — saath me real-life examples, datasheet specifications, aur aapke project ([esp32_npm1300_demo.ino](../firmware/esp32_npm1300_demo/esp32_npm1300_demo.ino) & [npm1300_gui.py](../python_gui/npm1300_gui.py)) me test karne ke commands bhi diye gaye hain.

---

## nPM1300 Kya Hai? (1-Minute Overview)

Normally ek battery-powered product banane ke liye aapko alag-alag ICs lagani padti hain:
* Battery charger IC
* USB current limiter / power-path MOSFET
* 2 Buck converters (DC-DC)
* 2 LDOs ya Load Switches
* Voltage/Current/Temperature monitor ADC
* Watchdog timer + Reset controller + LED drivers

**nPM1300** ye saare kaam **ek hi chhoti chip** me karta hai aur ESP32 / MCU se **I2C (address `0x6B`)** ke through control hota hai.

---

## 1. USB Input & Dynamic Power-Path (`VBUSIN` / `VSYS`)

### Yeh Kya Karta Hai?
* **VBUS Input (`4.0 V – 5.5 V`, `22 V` tolerant):** USB port se power leta hai aur input current limit (`100 mA` se `1500 mA`, `100 mA` steps me) set kar sakta hai taaki USB port overload na ho.
* **USB-C CC Detection (`CC1` / `CC2`):** Automatically detect karta hai ki charger `Default USB`, `1.5 A`, ya `3.0 A` capable hai.
* **Dynamic Power-Path Management (`VSYS`):**
  * `VSYS` aapke system ki main unregulated power rail hai (**max `1.0 A` battery se**, **max `1.5 A` USB se**).
  * Jab USB connected hoti hai, nPM1300 **pehle system (`VSYS`) ko power deta hai** aur bacha hua current battery charge karne me lagata hai.
  * Agar load achanak badh jaye, toh battery aur USB milkar supply dete hain (**Supplement Mode**).
  * USB nikalte hi bina glitch ke supply battery par shift ho jaati hai.
* **VBUS Suspend Mode:** Software se USB input ko disconnect/suspend kar sakte hain (jaise USB suspend compliance ke liye).

### Easy Example
> Maan lo aapka device `500 mA` USB adapter par chal raha hai aur battery `300 mA` se charge ho rahi hai. Achanak aapke circuit ka Wi-Fi transmitter `400 mA` mangta hai. nPM1300 USB limit (`500 mA`) todne ki jagah battery charging thodi kam karega taaki main circuit (`VSYS`) bilkul band na ho!

### Try It (GUI / Serial)
* **GUI Tab:** `Charger & VBUS` → `VBUS Limit (mA)` / `VBUS Suspend ON`
* **Serial:** `SET:VBUS:ILIM:1000` | `SET:VBUS:SUSPEND:1` | `SET:VBUS:SUSPEND:0`

---

## 2. Smart Battery Charger (`CHARGER`)

### Yeh Kya Karta Hai?
* **Supported Batteries:** Li-ion, Li-poly, aur LiFePO4.
* **Charge Current (`ICHG`):** `32 mA` se `800 mA` tak (`2 mA` steps me) set kar sakte hain.
* **Termination Voltage (`VTERM`):** `3.50 V` se `4.45 V` (`3.50, 3.55, 3.60, 3.65, 4.00...4.45 V`) select kar sakte hain.
* **Automatic 4-Stage Charging Cycle:**
  1. **Trickle Charge:** Agar battery bahut discharged hai (`< 2.9 V` ya `< 2.5 V`), toh slow/safe current se charge shuru hota hai.
  2. **Constant Current (CC):** Battery ko full set `ICHG` current se fast charge karta hai.
  3. **Constant Voltage (CV):** Jab voltage `VTERM` par pahunchta hai, toh voltage constant rakh kar current dheere-dheere kam karta hai.
  4. **End-of-Charge & Auto-Recharge:** Jab current `ITERM` (`10%` ya `20%` of `ICHG`) se kam ho jaye, charging ruk jaati hai (`FULL`). Agar battery voltage thoda gire, toh **Auto-Recharge** fir se shuru ho jaata hai.
* **Safety Features:**
  * **NTC Thermistor (JEITA):** Battery temperature (Cold / Cool / Warm / Hot) dekh kar current ya voltage adjust karta hai (bina NTC wali battery ke liye NTC check OFF bhi kar sakte hain).
  * **Die Temp Protection:** Agar chip khud garam ho (`> 109 °C`), toh charging pause karke `~100 °C` par resume karta hai.
  * **Discharge Current Limit:** Battery se nikalne wala max current `200 mA` (high-accuracy fuel gauge ke liye) ya `1000 mA` (high power) par limit kar sakte hain.

### Easy Example
> * **Li-Ion 18650 (2000 mAh):** `VTERM = 4200 mV`, `ICHG = 500 mA`
> * **LiFePO4 Cell:** `VTERM = 3600 mV`, `ICHG = 400 mA`
> * **Small 150 mAh LiPo:** `VTERM = 4200 mV`, `ICHG = 100 mA` (battery safe rehti hai!)

### Try It (GUI / Serial)
* **GUI Tab:** `Charger & VBUS`
* **Serial:** `SET:CHG:VTERM:4200` | `SET:CHG:CURRENT:400` | `SET:CHG:TRICKLE:2900` | `SET:CHG:ITERM:10` | `SET:CHG:DISCH:1000` | `SET:CHG:NTC:0` | `SET:CHG:RESTART`

---

## 3. Dual Step-Down Buck Regulators (`BUCK1` & `BUCK2`)

### Yeh Kya Karte Hain?
nPM1300 me **2 independent high-efficiency DC-DC Buck converters** hain:
* **Output Voltage:** `1.0 V` se `3.3 V` (`100 mV` steps me).
* **Max Current:** `200 mA` har channel par (Efficiency ~`93%`).
* **3 Switching Modes:**
  * **`AUTO` (Default):** Light load (`< 40 mA`) par **Hysteretic/PFM mode** me chalta hai (battery bachane ke liye, quiescent current ~`1 µA` range me), aur heavy load (`> 90 mA`) par automatically **PWM mode** me aa jaata hai.
  * **`Forced PWM`:** Constant `3.6 MHz` switching — output ripple sirf `~5 mVpp` rehta hai! **RF / BLE / Wi-Fi / Audio circuits** ke liye best.
  * **`Forced PFM`:** Hamesha power-saving hysteretic mode (`~50 mVpp` ripple).
* **Normal vs Retention Voltage (`VRET`):** Har Buck ke paas 2 voltage registers hote hain (`NORMVOUT` aur `RETVOUT`). Ek GPIO pin toggle karke bina I2C command ke voltage turant kam (sleep retention) ya normal kar sakte hain!
* **Active Pull-Down (`2 kΩ`):** Buck OFF karte hi output capacitor ko tezi se `0 V` par discharge karne ke liye.
* **Startup `VSET1`/`VSET2` Resistors:** Power-on par bina MCU ke default voltage set karne ke liye (`P13`/`P14` on EK).

### Easy Example
> Maan lo aapka main MCU/sensor board `1.8 V` par chalta hai. Normal kaam me `BUCK1 = 1.8 V` rakhte hain. Jab MCU deep sleep me jaye, toh ek GPIO se `BUCK1` ko `VRET = 1.2 V` par shift kar dete hain — bina I2C chalaye power half ho jaati hai! Aur jab sensor reading leni ho tab `Forced PWM` ON kar dete hain taaki noise na aaye.

### Try It (GUI / Serial)
* **GUI Tab:** `Buck (BUCK1/2)`
* **Serial:** `SET:BUCK1:VOUT:1800` | `SET:BUCK1:VRET:1200` | `SET:BUCK1:MODE:PWM` | `SET:BUCK1:PD:1` | `SET:BUCK1:ENABLE` | `SET:BUCK1:DISABLE`

> **EK Board Warning:** Default nPM1300-EK par `BUCK2` (`3.0 V`) hi `P18` jumper ke through `VDDIO` (I2C logic supply) deta hai. Isliye `BUCK2` ko OFF na karein jab tak `VDDIO` alag se `1.7V+` par na diya ho.

---

## 4. Dual Load Switches / LDOs (`LDSW1/LDO1` & `LDSW2/LDO2`) — Main Circuit Power Switch!

### Yeh Kya Karte Hain?
nPM1300 me 2 dual-purpose channels hain — har channel ko aap software se **ya toh Load Switch** bana sakte hain **ya LDO Regulator**:

| Mode | Max Current | Voltage Behavior | Best Use Case |
| :--- | :--- | :--- | :--- |
| **Load Switch (`LDSW`)** | **`100 mA`** | Input (`LSIN`) ko seedhe output (`LSOUT`) par pass karta hai (`200 mΩ` switch, sirf `60 nA` extra IQ) | Kisi subsystem ya **main circuit ki supply ko ON/OFF** karna bina external MOSFET lagaye! |
| **LDO Regulator (`LDO`)** | **`50 mA`** (`10 mA` if `<1.2V`) | Regulated **`1.0 V – 3.3 V`** (`100 mV` steps), low noise (`50 dB PSRR`), `25 mV` dropout (`VIN >= 2.6 V`) | Analog sensors, ADC reference, audio mic, ya alag voltage rail banana |

* **Soft-Start (`25 / 50 / 75 / 100 mA`):** Switch ON karte waqt inrush current spike rokne ke liye (taaki capacitor charge hone par `VSYS` dip na ho).
* **Active Discharge (`2 kΩ`):** Switch OFF karte hi output load ki capacitor voltage turant zero karne ke liye.
* **GPIO Edge Control:** EK par button (`SW2`/`SW3`/`SW4`) ya ESP32 ke ek digital pin se seedhe Load Switch/LDO ko ON/OFF kar sakte hain.

### Easy Example (Bina Alag Circuit Ke Main Supply ON/OFF)
> Aapke paas ek GPS/Display/Sensor module hai jo sleep me bhi `5 mA` waste karta hai. Aap `P8` (`OUT1`) par us module ko lagate hain aur `LDSW1` ko **Load Switch Mode** me rakhte hain:
> * Kaam ke waqt GUI me **MAIN CIRCUIT SUPPLY → `LDSW1` → POWER ON** dabate hain → module ko power mil jaati hai.
> * Kaam khatam hote hi **POWER OFF** dabate hain → module ki supply bilkul `0 V` cut ho jaati hai (`Active Discharge` ke saath), aur battery waste zero!

### Try It (GUI / Serial)
* **GUI Top Bar:** `MAIN CIRCUIT SUPPLY SWITCH` → `LDSW1` → `POWER ON` / `POWER OFF` / `CYCLE (300ms)`
* **GUI Tab:** `Load Switch / LDO`
* **Serial:** `SET:LDSW1:TYPE:LDSW` | `SET:LDSW1:SS:50` | `SET:LDSW1:DISCH:1` | `SET:LDSW1:ENABLE` | `SET:LDSW1:TYPE:LDO` | `SET:LDSW1:VOUT:2800`

---

## 5. 5x Programmable GPIOs (`GPIO0` – `GPIO4`)

### Yeh Kya Karte Hain?
nPM1300 ke paas khud ke **5 GPIOs** hain (`VDDIO` voltage level par, header `P12` par available, aur `GPIO0/1/2` EK ke buttons `SW2/SW3/SW4` se jude hain). Har pin ko aap in 10 modes me set kar sakte hain:
* **Inputs (`0–4`):** Normal Input, Internally High/Low, Rising Edge Event, Falling Edge Event (interrupt generate karne ke liye).
* **Special Outputs (`5–7`):**
  * `GPOIRQ` (Mode 5): Koi bhi PMIC event (button press, VBUS plug, charge full, error) hone par MCU ko interrupt bhejta hai.
  * `GPORESET` (Mode 6): Watchdog expire hone par MCU ko `100 ms` active-low RESET pulse deta hai.
  * `GPOPLW` (Mode 7): Power-Fail Comparator (`POF`) trigger hone par warning signal deta hai.
* **General Purpose Output (`8–9`):** Directly **HIGH (`VDDIO`)** ya **LOW (`GND`)** drive karein (jaise ESP32 se PMIC ke extra GPIO expander ki tarah use karna!).
* **Pin Options:** `1 mA` ya `6 mA` drive strength, Pull-Up, Pull-Down, Open-Drain, aur Hardware Debounce.

### Easy Example
> Aapke ESP32 ke pins kam pad rahe hain, ya aap chahte hain ki EK par laga button `SW2` (`GPIO0`) dabane se `LDSW1` direct ON/OFF ho jaye:
> 1. `GPIO0` ko `Input + Pull-Up + Debounce` par set karein.
> 2. `LDSW1` ke `Hardware GPIO Switch` me `GPIO 0 (SW2)` bind karein.
> Ab button dabane par bina code likhe hardware se supply control hogi!

### Try It (GUI / Serial)
* **GUI Tab:** `GPIO & LEDs`
* **Serial:** `SET:GPIO:3:OUT:HIGH` | `SET:GPIO:3:OUT:LOW` | `SET:GPIO:0:INPUT`

---

## 6. 3x Low-Side LED Drivers (`LED0`, `LED1`, `LED2`)

### Yeh Kya Karte Hain?
* **3 Constant-Current `5 mA` Low-Side Sinks** (EK par `LD1` Red, `LD2` Green, `LD3` Amber; `P9` aur `P17` par accessible).
* Har LED ke **4 Modes** hain:
  * **`0: ERROR`** — Charger error aane par automatically blink/ON hota hai.
  * **`1: CHARGING`** — Battery charge hote waqt automatically ON aur full hote hi OFF ho jaata hai!
  * **`2: HOST`** — Software (`SET`/`CLR`) se manually ON/OFF karein (ya RGB LED / open-drain output ki tarah chalayein).
  * **`3: NOT USED`** — Disabled.

### Easy Example
> `LED0` ko `ERROR` mode aur `LED1` ko `CHARGING` mode me chhod dein — bina ESP32 code chalaye PMIC khud charging status aur error dikhayega. `LED2` ko `HOST` mode me rakh kar apni app ka heartbeat LED bana sakte hain!

### Try It (GUI / Serial)
* **GUI Tab:** `GPIO & LEDs` → `Start LED Sequence Test`
* **Serial:** `SET:LED:2:MODE:2` | `SET:LED:2:ON` | `SET:LED:2:OFF`

---

## 7. 10-bit System Monitor ADC (`ADC`)

### Yeh Kya Karta Hai?
nPM1300 ke andar ek **10-bit SAADC** hai (`250 µs` conversion time) jo bina kisi external voltage divider ya current sense resistor ke ye sab measure karta hai:
* **`VBAT`:** `0 – 5.0 V` (`±1%` accuracy)
* **`IBAT`:** Charging aur Discharging dono direction ka battery current (`mA`)
* **`VBUS`:** `0 – 7.5 V` (`±1.5%` accuracy)
* **`VSYS`:** `0 – 6.375 V` (`±1.5%` accuracy)
* **`Die Temperature`:** Chip ka internal temperature (`°C`)
* **`NTC Thermistor`:** Battery temperature ADC (`Hi-Z`, `10 kΩ`, `47 kΩ`, `100 kΩ` selectable)

### Easy Example
> GUI ke top Hero Cards me jo live `VBAT`, `IBAT`, `Power (mW)`, `VSYS`, `Die Temp (°C)`, aur Sparkline waveform dikhta hai, wo sab isi internal ADC se aa raha hai — koi external INA219 ya multimeter jodne ki zaroorat nahi!

---

## 8. Power-Fail Comparator (`POF`)

### Yeh Kya Karta Hai?
* Yeh lagatar **`VSYS` voltage** ko monitor karta hai.
* Aap **`2.6 V` se `3.5 V`** ke beech ek threshold set kar sakte hain (with active-low ya active-high polarity).
* Jaise hi `VSYS` is threshold se niche girta hai, `1 ms` ke andar `GPOPLW` GPIO pin par **early warning** deta hai, aur `30 ms` baad system ko safely power-down/reset kar deta hai.

### Easy Example
> Agar user battery chalte-chalte nikal de ya battery dead hone lage (`VSYS < 3.0 V`), toh `POF` 30 ms pehle ESP32 ko warning pin se jagaa deta hai taaki ESP32 apna zaroori sensor data Flash/EEPROM me save kar sake!

### Try It (GUI / Serial)
* **GUI Tab:** `POF, Timer & Power` → `Power-Fail Comparator (POF)`
* **Serial:** `SET:POF:1:0:4` (Enable POF, Active-Low, `3.0 V` threshold)

---

## 9. 24-bit Timer, Watchdog & Boot Monitor (`TIMER`)

### Yeh Kya Karta Hai?
Ek hi 24-bit low-power timer 5 alag kaamon ke liye use ho sakta hai (`16 ms` slow prescaler = max ~`74.5 hours`, ya `2 ms` fast prescaler = max ~`9 hours`):
1. **Boot Monitor (Mode 0):** Agar boot hone ke `10 seconds` ke andar host MCU I2C par timer stop na kare, toh PMIC system ko power-cycle kar deta hai (firmware hang recovery).
2. **Watchdog Warning (Mode 1) / Watchdog Reset (Mode 2):** Agar host MCU periodic **`WATCHDOGKICK`** bhejna band kar de (code freeze ho jaye), toh PMIC `NRESETOUT` GPIO se reset pulse (`100 ms`) deta hai ya poori chip power-cycle kar deta hai!
3. **General Purpose Timer (Mode 3):** Timed interrupt generate karne ke liye.
4. **Wake-up Timer (Mode 4):** **Hibernate Mode** se fixed time baad automatic wake-up karne ke liye.

### Easy Example
> Aap ESP32 me remote IoT node chala rahe hain. Agar ESP32 kisi Wi-Fi bug ki wajah se hang ho jaye, toh normal internal watchdog kabhi-kabhi fail ho sakta hai — lekin nPM1300 ka **Hardware Watchdog** 10 second me poore ESP32 ki power off karke 100 ms baad fresh boot kar dega!

### Try It (GUI / Serial)
* **GUI Tab:** `POF, Timer & Power` → `24-bit Timer, Watchdog & Boot Monitor`
* **Serial:** `SET:TIMER:CFG:2:0:625` (Watchdog Reset, 16ms prescaler, ~10s) → `SET:TIMER:START` → `SET:TIMER:KICK`

---

## 10. Ship Mode, Hibernate Mode, Reset & Error Log (`SHIP` / `SHPHLD` / `ERRLOG`)

### Yeh Kya Karte Hain?
* **Ship Mode (`TASKENTERSHIPMODE`):** Battery ko system se poori tarah disconnect kar deta hai (ultra-low quiescent current).
  * **Wake-up kaise hota hai?** Sirf **`SHPHLD` (`SW1`)** button ko configured time (`16 ms – 3008 ms`, default `96 ms`) tak dabane par, ya **USB (`VBUS`)** lagane par!
* **Hibernate Mode (`TASKENTERHIBERNATE`):** Ship Mode jaisa hi ultra-low power sleep, bas andar **Wake-up Timer** chalta rehta hai — matlab aap bol sakte hain *"10 second baad apne aap ON ho jao"*! *(Note: Ship aur Hibernate tabhi kaam karte hain jab USB VBUS unplugged ho.)*
* **Long-Press Hard Reset (`LPRESETCONFIG`):** Agar device bilkul hang ho jaye, toh **`SW1` (`SHPHLD`)** ko `10 seconds` dabane par (ya 2-button mode me **`SW1 + SW2`** dabane par) hard power-cycle hota hai.
* **Software Power Cycle (`TASKSWRESET`):** EK command se poori chip ko `100 ms` ke liye OFF karke fresh reboot karna.
* **Reset Cause & Scratch Memory (`RSTCAUSE`, `SCRATCH0/1`):** Battery lagne ke baad pichhla reset kis wajah se hua (Ship exit, Watchdog, Long press, Thermal shutdown, POF, SW reset) aur 2 byte scratch memory jo power cycle ke baad bhi safe rehti hai.

### Easy Example
> Aapne ek product banaya aur courier se bhejna hai. Factory me testing ke baad **Enter Ship Mode** click kar dein — battery connected rehte hue bhi mahino tak drain nahi hogi. Customer ke paas pahunch kar jab wo power button (`SW1`) dabayega, product turant ON ho jayega!

### Try It (GUI / Serial)
* **GUI Tab:** `POF, Timer & Power`
* **Serial:** `SET:HIBERNATE:10` | `SET:SHIPMODE` | `SET:SWRESET` | `SET:ERR:CLEAR`

---

## 11. Raw I2C Register Inspector (`Register Lab`)

nPM1300 ke har register ka **16-bit address** hota hai (e.g. `0x0804` = `LDSWSTATUS`). Agar aap kisi naye register ya bitfield par experiment karna chahte hain, toh bina firmware dubara flash kiye GUI ke **Register Lab & Wiring** tab se direct Read/Write kar sakte hain:
* **Read:** `REG:READ:0804`
* **Write:** `REG:WRITE:0804:01`

---

## Quick Board Connection Reference (ESP32 + nPM1300-EK + Main Circuit)

1. **ESP32 ↔ nPM1300-EK (`P11` TWI):**
   * `GPIO 21 (SDA)` → `P11 SDA`
   * `GPIO 22 (SCL)` → `P11 SCL`
   * `ESP32 GND` → `P11 GND`
   * **`J4` (nPM CONTROLLER USB-C) UNPLUGGED rakhein** taaki I2C bus par clash na ho.
   * `P18` par default `VDDIO ↔ VOUT2` jumper laga rehne dein (ya `P18` hata kar `3.3V` ko `P11 VDDIO` par dein).
2. **Power & Battery:**
   * USB-C cable **`J3` (USB PMIC)** me lagayein.
   * Battery **`J1`** (Pin 1 = GND!) ya **`P1` (`VBAT`/`GND`)** par lagayein + **`P1` Pin 1–2 (`VBATIN ↔ VBAT`)** jumper lagayein.
3. **Main Circuit Supply ON/OFF via `P8` (`LDSW1`/`LDSW2`):**
   * `P15` par Pin 1–2 (`VOUT1 ↔ LSIN1`) / Pin 3–4 (`VOUT2 ↔ LSIN2`) jumper **laga** rakhein.
   * `P15` par Pin 5–6 aur Pin 7–8 ke dummy load jumpers **hata dein**.
   * Load Switch mode ke liye `P16` jumpers **hata dein**; LDO mode ke liye `P16` jumpers **laga dein**.
   * Apne Main Circuit ka **(+)** → **`P8 OUT1` (ya `OUT2`)** aur **(-)** → **`GND`** par connect karein, aur GUI ke top **MAIN CIRCUIT SUPPLY SWITCH** se ON/OFF karein!
