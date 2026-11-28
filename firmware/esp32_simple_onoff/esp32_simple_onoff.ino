#include <Wire.h>

#define NPM1300_ADDR 0x6B

// VBUS & Charger Registers
#define EVENTSBCHARGER0CLR   0x0007
#define EVENTSBCHARGER1CLR   0x000B
#define TASKUPDATEILIMSW     0x0200
#define VBUSINILIM0          0x0201
#define VBUSINSTATUS         0x0207
#define TASKRELEASEERR       0x0300
#define TASKCLEARCHGERR      0x0301
#define TASKCLEARSAFETYTIMER 0x0302
#define BCHGENABLESET        0x0304
#define BCHGENABLECLR        0x0305
#define BCHGDISABLESET       0x0306
#define BCHGDISABLECLR       0x0307
#define BCHGISETMSB          0x0308
#define BCHGISETLSB          0x0309
#define BCHGVTERM            0x030C
#define BCHGVTERMR           0x030D
#define NTCSTATUS            0x0332
#define BCHGCHARGESTATUS     0x0334
#define BCHGERRREASON        0x0336
#define BCHGVBATLOWCHARGE    0x0350

// Buck & ADC Registers
#define BUCK1ENASET          0x0400
#define BUCK1ENACLR          0x0401
#define BUCK2ENASET          0x0402
#define BUCK1NORMVOUT        0x0408
#define BUCK2NORMVOUT        0x040A
#define BUCKSWCTRLSEL        0x040F
#define BUCKCTRL0            0x0415
#define TASKVBATMEASURE      0x0500
#define TASKVBUS7MEASURE     0x0507
#define ADCNTCRSEL           0x050A
#define ADCVBATRESULTMSB     0x0511
#define ADCGP0RESULTLSBS     0x0515
#define ADCVBAT3RESULTMSB    0x0519
#define ADCGP1RESULTLSBS     0x051A

// GPIO, LED, Ship & Error Registers
#define GPIOMODE0            0x0600
#define GPIOPUEN0            0x060A
#define GPIOPDEN0            0x060F
#define GPIODEBOUNCE0        0x0619
#define GPIOSTATUS           0x061E
#define LEDDRV0MODESEL       0x0A00
#define LEDDRV1MODESEL       0x0A01
#define LEDDRV2MODESEL       0x0A02
#define LEDDRV2SET           0x0A07
#define LEDDRV2CLR           0x0A08
#define TASKSHPHLDCFGSTROBE  0x0B01
#define TASKENTERSHIPMODE    0x0B02
#define SHPHLDCONFIG         0x0B04
#define SHPHLDSTATUS         0x0B05
#define LPRESETCONFIG        0x0B06
#define TASKCLRERRLOG        0x0E00
#define RSTCAUSE             0x0E03

// Most ESP32 DevKits have onboard blue LED on GPIO 2
#define ESP32_LED_PIN 2

// Timing settings (ms)
#define ON_CONFIRM_MS  750    // + 1008ms HW SHPHLD + ~250ms ESP32 boot = ~2.0s hold to ON
#define OFF_HOLD_MS    3000   // 3.0s hold to OFF
#define WAKE_HOLD_MS   2000   // 2.0s hold to wake from USB Charging-Standby

bool sw1ReleasedSinceBoot = false;
bool inChargingStandby    = false;
bool lastVbusPresent      = false;

bool writeReg(uint16_t reg, uint8_t value) {
  Wire.beginTransmission(NPM1300_ADDR);
  Wire.write((uint8_t)(reg >> 8));
  Wire.write((uint8_t)(reg & 0xFF));
  Wire.write(value);
  return (Wire.endTransmission() == 0);
}

uint8_t readReg(uint16_t reg) {
  Wire.beginTransmission(NPM1300_ADDR);
  Wire.write((uint8_t)(reg >> 8));
  Wire.write((uint8_t)(reg & 0xFF));
  if (Wire.endTransmission(false) != 0) return 0xFF;
  Wire.requestFrom(NPM1300_ADDR, (uint8_t)1);
  if (Wire.available()) return Wire.read();
  return 0xFF;
}

void enableBatteryCharging() {
  // 0. Disable charger FIRST (Datasheet requirement before changing ICHG/VTERM)
  writeReg(BCHGENABLECLR, 0x03);
  delay(15);

  // 1. Set VBUS input limit = 1000 mA
  writeReg(VBUSINILIM0, 10);
  writeReg(TASKUPDATEILIMSW, 0x01);

  // 2. Set 4.20V VTERM & 200 mA Charge Current (safe for all Li-Ion/LiPo cells)
  writeReg(BCHGVTERM, 0x08);
  writeReg(BCHGVTERMR, 0x08);
  writeReg(BCHGISETMSB, 50); // 50 * 4 = 200 mA
  writeReg(BCHGISETLSB, 0);

  // 3. Bypass NTC check (so EK works without NTC thermistor) & enable auto-recharge
  writeReg(ADCNTCRSEL, 0x00);
  writeReg(BCHGDISABLESET, 0x06); // Disable NTC check (bit 1) + safety disable (bit 2)
  writeReg(BCHGDISABLECLR, 0x01); // Enable auto-recharge
  writeReg(BCHGVBATLOWCHARGE, 0x01);

  // 4. Clear latched errors, safety timers & charger events
  writeReg(TASKCLRERRLOG, 0x01);
  writeReg(TASKRELEASEERR, 0x01);
  writeReg(TASKCLEARCHGERR, 0x01);
  writeReg(TASKCLEARSAFETYTIMER, 0x01);
  writeReg(EVENTSBCHARGER0CLR, 0xFF);
  writeReg(EVENTSBCHARGER1CLR, 0xFF);

  // 5. Ensure EK Green LED (LD2 = LED1) is in CHARGING indication mode
  writeReg(LEDDRV0MODESEL, 0x00); // Red = ERROR
  writeReg(LEDDRV1MODESEL, 0x01); // Green = CHARGING

  // 6. Enable Charger + Full Cool Current
  delay(10);
  writeReg(BCHGENABLESET, 0x03);
}

void enterShipModeImmediate() {
  if (readReg(VBUSINSTATUS) & 0x01) {
    // Never trap in while(true) when J3 USB VBUS is present
    return;
  }
  digitalWrite(ESP32_LED_PIN, LOW);
  writeReg(LEDDRV2MODESEL, 0x02);
  writeReg(LEDDRV2CLR, 0x01);

  writeReg(TASKCLRERRLOG, 0x01);
  writeReg(SHPHLDCONFIG, 0x06); // 1008 ms wake debounce
  writeReg(TASKSHPHLDCFGSTROBE, 0x01);
  delay(20);
  writeReg(TASKENTERSHIPMODE, 0x01);

  while (true) {
    delay(100);
  }
}

void setActiveUiState(bool active) {
  inChargingStandby = !active;
  writeReg(LEDDRV2MODESEL, 0x02);
  if (active) {
    writeReg(BUCK1ENASET, 0x01);
    writeReg(LEDDRV2SET, 0x01);
    digitalWrite(ESP32_LED_PIN, HIGH);
  } else {
    writeReg(BUCK1ENACLR, 0x01); // Cut BUCK1 loads in standby; keep charger + Green LED ON
    writeReg(LEDDRV2CLR, 0x01);
    digitalWrite(ESP32_LED_PIN, LOW);
  }
}

void setup() {
  pinMode(ESP32_LED_PIN, OUTPUT);
  digitalWrite(ESP32_LED_PIN, LOW);

  Serial.begin(115200);
  Wire.begin(21, 22);
  Wire.setClock(100000);
  delay(150); // Allow VBUSINSTATUS debounce after power-on

  uint8_t rstCause   = readReg(RSTCAUSE);
  bool    vbusAtBoot = (readReg(VBUSINSTATUS) & 0x01) != 0;
  bool    fromShip   = (rstCause != 0xFF) && ((rstCause & 0x01) != 0);

  // Only require 2s SW1 hold if woken by button (NOT when woken by plugging J3 USB!)
  if (fromShip && !vbusAtBoot) {
    unsigned long confirmStart = millis();
    while (millis() - confirmStart < ON_CONFIRM_MS) {
      if (readReg(SHPHLDSTATUS) != 0) {
        enterShipModeImmediate();
      }
      delay(20);
    }
  }
  writeReg(TASKCLRERRLOG, 0x01);

  // 1. Set BUCK1 & BUCK2 = 3.3V with active pull-downs
  writeReg(BUCK1NORMVOUT, 23);
  writeReg(BUCK2NORMVOUT, 23);
  writeReg(BUCKSWCTRLSEL, 0x03);
  writeReg(BUCKCTRL0, 0x0C);
  writeReg(BUCK2ENASET, 0x01);

  // 2. Configure SW2 (GPIO0), SW3 (GPIO1), SW4 (GPIO2)
  for (uint8_t i = 0; i < 3; i++) {
    writeReg(GPIOMODE0 + i, 0x00);
    writeReg(GPIOPDEN0 + i, 0x00);
    writeReg(GPIOPUEN0 + i, 0x01);
    writeReg(GPIODEBOUNCE0 + i, 0x01);
  }

  // 3. Configure SHPHLD (SW1) wake-up = 1008 ms
  writeReg(SHPHLDCONFIG, 0x06);
  writeReg(LPRESETCONFIG, 0x00);
  writeReg(TASKSHPHLDCFGSTROBE, 0x01);

  // 4. Enable Battery Charger + Green CHG LED!
  enableBatteryCharging();
  lastVbusPresent = (readReg(VBUSINSTATUS) & 0x01) != 0;

  // 5. If woken from Ship Mode by J3 USB -> stay in Charging Standby (Green CHG LED ON)
  //    Otherwise -> full Active Mode!
  if (fromShip && vbusAtBoot) {
    setActiveUiState(false);
    Serial.println("Woke by J3 USB -> Charging Standby (Green CHG LED ON). Hold SW1 2s to turn ON.");
  } else {
    setActiveUiState(true);
    Serial.println("SYSTEM ON + CHARGER ENABLED! (Hold SW1 3s = OFF / Charging Standby)");
  }
  sw1ReleasedSinceBoot = (readReg(SHPHLDSTATUS) != 0);
}

unsigned long lastBlinkMs = 0;
unsigned long lastDiagMs  = 0;
bool ledState = true;
unsigned long sw1HoldStart = 0;

void printChargerDiag() {
  writeReg(TASKVBATMEASURE, 0x01);
  writeReg(TASKVBUS7MEASURE, 0x01);
  delay(3);
  uint16_t vbatAdc = ((uint16_t)readReg(ADCVBATRESULTMSB) << 2) | (readReg(ADCGP0RESULTLSBS) & 0x03);
  uint16_t vbusAdc = ((uint16_t)readReg(ADCVBAT3RESULTMSB) << 2) | ((readReg(ADCGP1RESULTLSBS) >> 6) & 0x03);
  float vbat = (vbatAdc * 5.0f) / 1023.0f;
  float vbus = (vbusAdc * 7.5f) / 1023.0f;

  uint8_t vbusStat = readReg(VBUSINSTATUS);
  uint8_t chgStat  = readReg(BCHGCHARGESTATUS);
  uint8_t chgEn    = readReg(BCHGENABLESET);
  uint8_t err      = readReg(BCHGERRREASON);
  uint8_t ntc      = readReg(NTCSTATUS);

  Serial.print("DIAG | VBUS="); Serial.print(vbus, 2);
  Serial.print("V (stat=0x"); Serial.print(vbusStat, HEX);
  Serial.print(") | VBAT="); Serial.print(vbat, 2);
  Serial.print("V | CHG_EN="); Serial.print(chgEn, HEX);
  Serial.print(" | CHG_STAT=0x"); Serial.print(chgStat, HEX);
  Serial.print(" | ERR=0x"); Serial.print(err, HEX);
  Serial.print(" | NTC=0x"); Serial.println(ntc, HEX);

  // Auto-kickstart if VBUS is present and charger stopped with error or disabled
  if ((vbusStat & 0x01) && (err != 0 || !(chgEn & 0x01))) {
    enableBatteryCharging();
  }
}

void loop() {
  bool vbusNow = (readReg(VBUSINSTATUS) & 0x01) != 0;

  // Auto-enable charger whenever J3 USB is plugged in
  if (vbusNow && !lastVbusPresent) {
    delay(150); // Allow VBUS debounce
    enableBatteryCharging();
    Serial.println("J3 USB Connected -> Charging Started!");
  }
  // If user put system in USB Charging Standby and then unplugged J3 USB -> enter true 0V Ship Mode!
  if (!vbusNow && lastVbusPresent && inChargingStandby) {
    Serial.println("J3 USB Unplugged during Standby -> Entering 0V Ship Mode!");
    Serial.flush();
    enterShipModeImmediate();
  }
  lastVbusPresent = vbusNow;

  if (millis() - lastDiagMs >= 2000) {
    lastDiagMs = millis();
    printChargerDiag();
  }

  // Blink ESP32 Blue LED only when Active (not in Charging Standby)
  if (!inChargingStandby && (millis() - lastBlinkMs >= 400)) {
    lastBlinkMs = millis();
    ledState = !ledState;
    digitalWrite(ESP32_LED_PIN, ledState ? HIGH : LOW);
  }

  // SW1 (SHPHLD) button handling
  uint8_t shphld = readReg(SHPHLDSTATUS);
  if (shphld != 0) {
    sw1ReleasedSinceBoot = true;
    sw1HoldStart = 0;
  } else if (sw1ReleasedSinceBoot) {
    if (sw1HoldStart == 0) {
      sw1HoldStart = millis();
    } else {
      unsigned long heldMs = millis() - sw1HoldStart;
      if (!inChargingStandby && heldMs >= OFF_HOLD_MS) {
        if (vbusNow) {
          // J3 USB plugged: turn OFF loads/LEDs, keep Battery Charging ON!
          setActiveUiState(false);
          Serial.println("J3 USB Plugged -> Entered Charging Standby (Green CHG LED stays ON). Hold SW1 2s to wake.");
        } else {
          // Battery only: turn completely OFF (0V Ship Mode)
          digitalWrite(ESP32_LED_PIN, LOW);
          writeReg(LEDDRV2CLR, 0x01);
          while (readReg(SHPHLDSTATUS) == 0) delay(10);
          Serial.println("3s Hold -> Entering 0V Ship Mode!");
          Serial.flush();
          enterShipModeImmediate();
        }
        while (readReg(SHPHLDSTATUS) == 0) delay(10);
        sw1HoldStart = 0;
      } else if (inChargingStandby && heldMs >= WAKE_HOLD_MS) {
        setActiveUiState(true);
        Serial.println("2s Hold -> Woke from Charging Standby!");
        while (readReg(SHPHLDSTATUS) == 0) delay(10);
        sw1HoldStart = 0;
      }
    }
  }

  delay(25);
}
