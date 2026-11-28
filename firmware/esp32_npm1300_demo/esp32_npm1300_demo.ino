#include <Wire.h>

#define NPM1300_ADDR 0x6B

// =====================================================
// nPM1300 Complete 16-bit Register Map (Datasheet v1.3)
// =====================================================

// MAIN Subsystem (Base 0x0000)
#define TASKSWRESET          0x0001

// VBUSIN System Regulator (Base 0x0200)
#define TASKUPDATEILIMSW     0x0200
#define VBUSINILIM0          0x0201
#define VBUSINILIMSTARTUP    0x0202
#define VBUSSUSPEND          0x0203
#define USBCDETECTSTATUS     0x0205
#define VBUSINSTATUS         0x0207

// CHARGER Subsystem (Base 0x0300)
#define TASKRELEASEERR       0x0300
#define TASKCLEARCHGERR      0x0301
#define TASKCLEARSAFETYTIMER 0x0302
#define BCHGENABLESET        0x0304
#define BCHGENABLECLR        0x0305
#define BCHGDISABLESET       0x0306
#define BCHGDISABLECLR       0x0307
#define BCHGISETMSB          0x0308
#define BCHGISETLSB          0x0309
#define BCHGISETDISCHARGEMSB 0x030A
#define BCHGISETDISCHARGELSB 0x030B
#define BCHGVTERM            0x030C
#define BCHGVTERMR           0x030D
#define BCHGVTRICKLESEL      0x030E
#define BCHGITERMSEL         0x030F
#define BCHGILIMSTATUS       0x032D
#define NTCSTATUS            0x0332
#define DIETEMPSTATUS        0x0333
#define BCHGCHARGESTATUS     0x0334
#define BCHGERRREASON        0x0336
#define BCHGERRSENSOR        0x0337
#define BCHGCONFIG           0x033C
#define BCHGVBATLOWCHARGE    0x0350

// BUCK Subsystem (Base 0x0400)
#define BUCK1ENASET          0x0400
#define BUCK1ENACLR          0x0401
#define BUCK2ENASET          0x0402
#define BUCK2ENACLR          0x0403
#define BUCK1PWMSET          0x0404
#define BUCK1PWMCLR          0x0405
#define BUCK2PWMSET          0x0406
#define BUCK2PWMCLR          0x0407
#define BUCK1NORMVOUT        0x0408
#define BUCK1RETVOUT         0x0409
#define BUCK2NORMVOUT        0x040A
#define BUCK2RETVOUT         0x040B
#define BUCKENCTRL           0x040C
#define BUCKVRETCTRL         0x040D
#define BUCKPWMCTRL          0x040E
#define BUCKSWCTRLSEL        0x040F
#define BUCK1VOUTSTATUS      0x0410
#define BUCK2VOUTSTATUS      0x0411
#define BUCKCTRL0            0x0415
#define BUCKSTATUS           0x0434

// ADC / System Monitor (Base 0x0500)
#define TASKVBATMEASURE      0x0500
#define TASKNTCMEASURE       0x0501
#define TASKTEMPMEASURE      0x0502
#define TASKVSYSMEASURE      0x0503
#define TASKIBATMEASURE      0x0506
#define TASKVBUS7MEASURE     0x0507
#define ADCCONFIG            0x0509
#define ADCNTCRSEL           0x050A
#define ADCIBATMEASSTATUS    0x0510
#define ADCVBATRESULTMSB     0x0511
#define ADCNTCRESULTMSB      0x0512
#define ADCTEMPRESULTMSB     0x0513
#define ADCVSYSRESULTMSB     0x0514
#define ADCGP0RESULTLSBS     0x0515
#define ADCVBAT2RESULTMSB    0x0518
#define ADCVBAT3RESULTMSB    0x0519
#define ADCGP1RESULTLSBS     0x051A
#define ADCIBATMEASEN        0x0524

// GPIO Subsystem (Base 0x0600, pin 0..4 offset)
#define GPIOMODE_BASE        0x0600
#define GPIODRIVE_BASE       0x0605
#define GPIOPUEN_BASE        0x060A
#define GPIOPDEN_BASE        0x060F
#define GPIOOPENDRAIN_BASE   0x0614
#define GPIODEBOUNCE_BASE    0x0619
#define GPIOSTATUS           0x061E

// TIMER / WATCHDOG Subsystem (Base 0x0700)
#define TIMERSET             0x0700
#define TIMERCLR             0x0701
#define TIMERTARGETSTROBE    0x0703
#define WATCHDOGKICK         0x0704
#define TIMERCONFIG          0x0705
#define TIMERSTATUS          0x0706
#define TIMERHIBYTE          0x0708
#define TIMERMIDBYTE         0x0709
#define TIMERLOBYTE          0x070A

// LOADSW / LDO Subsystem (Base 0x0800)
#define TASKLDSW1SET         0x0800
#define TASKLDSW1CLR         0x0801
#define TASKLDSW2SET         0x0802
#define TASKLDSW2CLR         0x0803
#define LDSWSTATUS           0x0804
#define LDSW1GPISEL          0x0805
#define LDSW2GPISEL          0x0806
#define LDSWCONFIG           0x0807
#define LDSW1LDOSEL          0x0808
#define LDSW2LDOSEL          0x0809
#define LDSW1VOUTSEL         0x080C
#define LDSW2VOUTSEL         0x080D

// POF Power-Fail Comparator (Base 0x0900)
#define POFCONFIG            0x0900

// LEDDRV Subsystem (Base 0x0A00)
#define LEDDRV0MODESEL       0x0A00
#define LEDDRV1MODESEL       0x0A01
#define LEDDRV2MODESEL       0x0A02
#define LEDDRV0SET           0x0A03
#define LEDDRV0CLR           0x0A04
#define LEDDRV1SET           0x0A05
#define LEDDRV1CLR           0x0A06
#define LEDDRV2SET           0x0A07
#define LEDDRV2CLR           0x0A08

// SHIP / HIBERNATE / RESET Subsystem (Base 0x0B00)
#define TASKENTERHIBERNATE   0x0B00
#define TASKSHPHLDCFGSTROBE  0x0B01
#define TASKENTERSHIPMODE    0x0B02
#define TASKRESETCFG         0x0B03
#define SHPHLDCONFIG         0x0B04
#define SHPHLDSTATUS         0x0B05
#define LPRESETCONFIG        0x0B06

// ERRLOG / SCRATCH Subsystem (Base 0x0E00)
#define TASKCLRERRLOG        0x0E00
#define SCRATCH0             0x0E01
#define SCRATCH1             0x0E02
#define RSTCAUSE             0x0E03
#define CHARGERERRREASON     0x0E04
#define CHARGERERRSENSOR     0x0E05

// =====================================================
// Persistent Host Configuration State
// =====================================================
uint16_t cfgVbusIlimMa   = 1000;
uint16_t cfgChargeMa     = 200;
uint16_t cfgVtermMv      = 4200;
bool     cfgNtcEnabled   = false; // Disabled by default so EK works without NTC thermistor
bool     cfgRechargeEn   = true;
bool     cfgLowBatChg    = true;
bool     cfgCoolFullCur  = true;
bool     cfgButtonControl = true; // Enable EK SW2/SW3/SW4 standalone hardware button control

// =====================================================
// I2C READ / WRITE HELPERS
// =====================================================
bool writeReg(uint16_t reg, uint8_t value) {
  Wire.beginTransmission(NPM1300_ADDR);
  Wire.write((uint8_t)(reg >> 8));
  Wire.write((uint8_t)(reg & 0xFF));
  Wire.write(value);
  return (Wire.endTransmission() == 0);
}

bool readRegSafe(uint16_t reg, uint8_t &outVal) {
  Wire.beginTransmission(NPM1300_ADDR);
  Wire.write((uint8_t)(reg >> 8));
  Wire.write((uint8_t)(reg & 0xFF));
  if (Wire.endTransmission(false) != 0) return false;
  Wire.requestFrom(NPM1300_ADDR, (uint8_t)1);
  if (Wire.available()) {
    outVal = Wire.read();
    return true;
  }
  return false;
}

uint8_t readReg(uint16_t reg) {
  uint8_t val = 0;
  readRegSafe(reg, val);
  return val;
}

bool checkNPM1300() {
  Wire.beginTransmission(NPM1300_ADDR);
  return (Wire.endTransmission() == 0);
}

void writeRegBits(uint16_t reg, uint8_t mask, uint8_t value) {
  uint8_t cur = readReg(reg);
  cur = (cur & ~mask) | (value & mask);
  writeReg(reg, cur);
}

// =====================================================
// ENCODING HELPERS
// =====================================================
uint8_t encodeVterm(uint16_t mv) {
  static const uint16_t table[14] = {
    3500, 3550, 3600, 3650, 4000, 4050, 4100,
    4150, 4200, 4250, 4300, 4350, 4400, 4450
  };
  uint8_t bestIdx = 8; // 4.20V default
  uint16_t bestDiff = 65535;
  for (uint8_t i = 0; i < 14; i++) {
    uint16_t diff = (mv > table[i]) ? (mv - table[i]) : (table[i] - mv);
    if (diff < bestDiff) {
      bestDiff = diff;
      bestIdx = i;
    }
  }
  return bestIdx;
}

uint16_t decodeVterm(uint8_t idx) {
  static const uint16_t table[14] = {
    3500, 3550, 3600, 3650, 4000, 4050, 4100,
    4150, 4200, 4250, 4300, 4350, 4400, 4450
  };
  return (idx < 14) ? table[idx] : 4200;
}

uint8_t encodeVout100mV(uint16_t mv) {
  if (mv < 1000) mv = 1000;
  if (mv > 3300) mv = 3300;
  uint8_t val = (mv - 1000) / 100;
  return (val > 23) ? 23 : val;
}

// =====================================================
// GPIO INITIALIZATION & FULL PIN CONTROL
// =====================================================
void initGPIOs() {
  // Set GPIO 0-2 (EK Push Buttons SW2/SW3/SW4) & GPIO 3-4 as Inputs with Pull-Ups
  for (uint8_t i = 0; i < 5; i++) {
    writeReg(GPIOMODE_BASE + i, 0x00);      // Input mode
    writeReg(GPIOPDEN_BASE + i, 0x00);      // Disable pull-down
    writeReg(GPIOPUEN_BASE + i, 0x01);      // Enable pull-up (active-low buttons)
    writeReg(GPIOOPENDRAIN_BASE + i, 0x00); // Push-pull
    writeReg(GPIODEBOUNCE_BASE + i, (i < 3) ? 0x01 : 0x00); // Debounce EK buttons
  }
}

void setGpioConfig(uint8_t pin, uint8_t mode, uint8_t drive, uint8_t pu, uint8_t pd, uint8_t od, uint8_t deb) {
  if (pin > 4) return;
  writeReg(GPIOMODE_BASE + pin, mode & 0x0F);
  writeReg(GPIODRIVE_BASE + pin, drive ? 1 : 0);
  writeReg(GPIOPUEN_BASE + pin, pu ? 1 : 0);
  writeReg(GPIOPDEN_BASE + pin, pd ? 1 : 0);
  writeReg(GPIOOPENDRAIN_BASE + pin, od ? 1 : 0);
  writeReg(GPIODEBOUNCE_BASE + pin, deb ? 1 : 0);
  Serial.print("OK:GPIO:");
  Serial.print(pin);
  Serial.print(":CFG:");
  Serial.println(mode);
}

// =====================================================
// VBUS / SYSREG CONTROL
// =====================================================
void applyVbusLimit(uint16_t limit_ma) {
  uint16_t clamped = limit_ma;
  if (clamped < 100) clamped = 100;
  if (clamped > 1500) clamped = 1500;
  uint8_t val = (uint8_t)(clamped / 100);
  if (val < 1) val = 1;
  if (val > 15) val = 15;
  cfgVbusIlimMa = val * 100;

  writeReg(VBUSINILIM0, val);
  writeReg(TASKUPDATEILIMSW, 0x01);
}

void setVbusInputLimit(uint16_t limit_ma) {
  applyVbusLimit(limit_ma);
  Serial.print("OK:VBUS:ILIM:");
  Serial.println(cfgVbusIlimMa);
}

void setVbusSuspend(bool suspend) {
  writeReg(VBUSSUSPEND, suspend ? 0x01 : 0x00);
  Serial.print("OK:VBUS:SUSPEND:");
  Serial.println(suspend ? 1 : 0);
}

// =====================================================
// CHARGER CONTROL (Non-destructive state updates)
// =====================================================
void applyChargerSettings() {
  applyVbusLimit(cfgVbusIlimMa);

  uint8_t vtermCode = encodeVterm(cfgVtermMv);
  writeReg(BCHGVTERM, vtermCode);
  writeReg(BCHGVTERMR, vtermCode);

  uint16_t ma = cfgChargeMa;
  if (ma < 32) ma = 32;
  if (ma > 800) ma = 800;
  uint8_t msb = (ma / 4) & 0xFF;
  uint8_t lsb = ((ma % 4) >= 2) ? 1 : 0;
  writeReg(BCHGISETMSB, msb);
  writeReg(BCHGISETLSB, lsb);

  // NTC & Recharge settings
  writeReg(ADCNTCRSEL, cfgNtcEnabled ? 0x01 : 0x00); // 10k or Hi-Z
  uint8_t disSet = 0;
  uint8_t disClr = 0;
  if (!cfgRechargeEn) disSet |= 0x01; else disClr |= 0x01;
  if (!cfgNtcEnabled) disSet |= 0x02; else disClr |= 0x02;
  if (disSet) writeReg(BCHGDISABLESET, disSet);
  if (disClr) writeReg(BCHGDISABLECLR, disClr);

  writeReg(BCHGVBATLOWCHARGE, cfgLowBatChg ? 0x01 : 0x00);
}

void clearChargerErrors() {
  writeReg(TASKCLRERRLOG, 0x01);
  writeReg(TASKRELEASEERR, 0x01);
  writeReg(TASKCLEARCHGERR, 0x01);
  writeReg(TASKCLEARSAFETYTIMER, 0x01);
}

void setChargerEnable(bool enable) {
  if (enable) {
    applyChargerSettings();
    clearChargerErrors();
    writeReg(BCHGENABLESET, cfgCoolFullCur ? 0x03 : 0x01);
    Serial.println("OK:CHG:ENABLED");
  } else {
    writeReg(BCHGENABLECLR, 0x03);
    Serial.println("OK:CHG:DISABLED");
  }
}

void restartCharger() {
  writeReg(BCHGENABLECLR, 0x03);
  delay(25);
  applyChargerSettings();
  clearChargerErrors();
  writeReg(BCHGENABLESET, cfgCoolFullCur ? 0x03 : 0x01);
  Serial.println("OK:CHG:RESTARTED");
}

void setChargeCurrent(uint16_t current_ma) {
  if (current_ma < 32) current_ma = 32;
  if (current_ma > 800) current_ma = 800;
  cfgChargeMa = current_ma;

  bool wasEnabled = (readReg(BCHGENABLESET) & 0x01) != 0;
  writeReg(BCHGENABLECLR, 0x01);
  delay(10);
  applyChargerSettings();
  delay(5);
  if (wasEnabled) {
    clearChargerErrors();
    writeReg(BCHGENABLESET, cfgCoolFullCur ? 0x03 : 0x01);
  }
  Serial.print("OK:CHG:CURRENT:");
  Serial.println(cfgChargeMa);
}

void setTerminationVoltage(uint16_t voltage_mv) {
  uint8_t idx = encodeVterm(voltage_mv);
  cfgVtermMv = decodeVterm(idx);

  bool wasEnabled = (readReg(BCHGENABLESET) & 0x01) != 0;
  writeReg(BCHGENABLECLR, 0x01);
  delay(10);
  applyChargerSettings();
  delay(5);
  if (wasEnabled) {
    clearChargerErrors();
    writeReg(BCHGENABLESET, cfgCoolFullCur ? 0x03 : 0x01);
  }
  Serial.print("OK:CHG:VTERM:");
  Serial.println(cfgVtermMv);
}

void setDischargeLimit(uint16_t limit_ma) {
  if (limit_ma <= 200) {
    writeReg(BCHGISETDISCHARGEMSB, 42);
    writeReg(BCHGISETDISCHARGELSB, 0);
    Serial.println("OK:CHG:DISCH:200");
  } else {
    writeReg(BCHGISETDISCHARGEMSB, 207);
    writeReg(BCHGISETDISCHARGELSB, 1);
    Serial.println("OK:CHG:DISCH:1000");
  }
}

// =====================================================
// BUCK REGULATORS CONTROL (BUCK1 / BUCK2)
// =====================================================
void setBuckEnable(uint8_t buck_num, bool enable) {
  writeReg(BUCKSWCTRLSEL, 0x03);
  if (buck_num == 1) writeReg(enable ? BUCK1ENASET : BUCK1ENACLR, 0x01);
  else if (buck_num == 2) writeReg(enable ? BUCK2ENASET : BUCK2ENACLR, 0x01);

  Serial.print("OK:BUCK");
  Serial.print(buck_num);
  Serial.print(":");
  Serial.println(enable ? "ENABLED" : "DISABLED");
}

void setBuckVoltage(uint8_t buck_num, uint16_t voltage_mv, bool retention) {
  writeReg(BUCKSWCTRLSEL, 0x03);
  uint8_t val = encodeVout100mV(voltage_mv);

  if (buck_num == 1) {
    writeReg(retention ? BUCK1RETVOUT : BUCK1NORMVOUT, val);
    if (!retention) writeReg(BUCK1ENASET, 0x01);
  } else if (buck_num == 2) {
    writeReg(retention ? BUCK2RETVOUT : BUCK2NORMVOUT, val);
    if (!retention) writeReg(BUCK2ENASET, 0x01);
  }
  writeReg(BUCKSWCTRLSEL, 0x03);

  Serial.print("OK:BUCK");
  Serial.print(buck_num);
  Serial.print(retention ? ":VRET:" : ":VOUT:");
  Serial.println(1000 + val * 100);
}

// modeStr: "AUTO", "PWM", "PFM"
void setBuckMode(uint8_t buck_num, const String& modeStr) {
  writeReg(BUCKSWCTRLSEL, 0x03);
  uint8_t ctrl0 = readReg(BUCKCTRL0);
  uint8_t pfmBit = (buck_num == 1) ? 0x01 : 0x02;

  if (modeStr == "PWM") {
    ctrl0 &= ~pfmBit;
    writeReg(BUCKCTRL0, ctrl0);
    writeReg(buck_num == 1 ? BUCK1PWMSET : BUCK2PWMSET, 0x01);
  } else if (modeStr == "PFM") {
    writeReg(buck_num == 1 ? BUCK1PWMCLR : BUCK2PWMCLR, 0x01);
    ctrl0 |= pfmBit;
    writeReg(BUCKCTRL0, ctrl0);
  } else { // AUTO
    writeReg(buck_num == 1 ? BUCK1PWMCLR : BUCK2PWMCLR, 0x01);
    ctrl0 &= ~pfmBit;
    writeReg(BUCKCTRL0, ctrl0);
  }

  writeReg(BUCKSWCTRLSEL, 0x03);
  uint8_t status = readReg(BUCKSTATUS);
  uint8_t actualMode = (buck_num == 1) ? (status & 0x03) : ((status >> 4) & 0x03);

  Serial.print("OK:BUCK");
  Serial.print(buck_num);
  Serial.print(":MODE:");
  Serial.print(modeStr);
  Serial.print(":HW_STATUS:");
  Serial.println(actualMode);
}

void setBuckPulldown(uint8_t buck_num, bool enable) {
  uint8_t bit = (buck_num == 1) ? 0x04 : 0x08;
  writeRegBits(BUCKCTRL0, bit, enable ? bit : 0);
  Serial.print("OK:BUCK");
  Serial.print(buck_num);
  Serial.print(":PD:");
  Serial.println(enable ? 1 : 0);
}

// type: "EN", "RET", "PWM"; gpio: 0=None, 1..5=GPIO0..4
void setBuckGpioCtrl(uint8_t buck_num, const String& type, uint8_t gpio, bool inv) {
  uint16_t reg = BUCKENCTRL;
  if (type == "RET") reg = BUCKVRETCTRL;
  else if (type == "PWM") reg = BUCKPWMCTRL;

  uint8_t cur = readReg(reg);
  if (buck_num == 1) {
    cur = (cur & ~0x47) | (gpio & 0x07) | (inv ? 0x40 : 0x00);
  } else {
    cur = (cur & ~0xB8) | ((gpio & 0x07) << 3) | (inv ? 0x80 : 0x00);
  }
  writeReg(reg, cur);
  Serial.print("OK:BUCK");
  Serial.print(buck_num);
  Serial.print(":GPIO:");
  Serial.println(type);
}

// =====================================================
// LOAD SWITCH / LDO CONTROL (LDSW1 & LDSW2)
// =====================================================
void setLdswType(uint8_t ch, bool is_ldo) {
  if (ch == 1) writeReg(LDSW1LDOSEL, is_ldo ? 0x01 : 0x00);
  else if (ch == 2) writeReg(LDSW2LDOSEL, is_ldo ? 0x01 : 0x00);

  Serial.print("OK:LDSW");
  Serial.print(ch);
  Serial.print(":TYPE:");
  Serial.println(is_ldo ? "LDO" : "LDSW");
}

void setLdswEnable(uint8_t ch, bool enable) {
  if (ch == 1) writeReg(enable ? TASKLDSW1SET : TASKLDSW1CLR, 0x01);
  else if (ch == 2) writeReg(enable ? TASKLDSW2SET : TASKLDSW2CLR, 0x01);

  Serial.print("OK:LDSW");
  Serial.print(ch);
  Serial.print(":");
  Serial.println(enable ? "ENABLED" : "DISABLED");
}

void setLdswVoltage(uint8_t ch, uint16_t voltage_mv) {
  uint8_t val = encodeVout100mV(voltage_mv);
  if (ch == 1) writeReg(LDSW1VOUTSEL, val);
  else if (ch == 2) writeReg(LDSW2VOUTSEL, val);

  Serial.print("OK:LDSW");
  Serial.print(ch);
  Serial.print(":VOUT:");
  Serial.println(1000 + val * 100);
}

void setLdswSoftStart(uint8_t ch, uint16_t ma) {
  uint8_t disMask = (ch == 1) ? 0x01 : 0x02;
  uint8_t selMask = (ch == 1) ? 0x0C : 0x30;
  uint8_t selShift = (ch == 1) ? 2 : 4;

  if (ma == 0) {
    writeRegBits(LDSWCONFIG, disMask, disMask);
  } else {
    uint8_t lvl = 0; // 25mA
    if (ma >= 100) lvl = 3;
    else if (ma >= 75) lvl = 2;
    else if (ma >= 50) lvl = 1;
    writeRegBits(LDSWCONFIG, disMask | selMask, (lvl << selShift));
  }
  Serial.print("OK:LDSW");
  Serial.print(ch);
  Serial.print(":SS:");
  Serial.println(ma);
}

void setLdswActiveDischarge(uint8_t ch, bool enable) {
  uint8_t mask = (ch == 1) ? 0x40 : 0x80;
  writeRegBits(LDSWCONFIG, mask, enable ? mask : 0);
  Serial.print("OK:LDSW");
  Serial.print(ch);
  Serial.print(":DISCH:");
  Serial.println(enable ? 1 : 0);
}

void setLdswGpioCtrl(uint8_t ch, uint8_t gpio, bool inv) {
  uint16_t reg = (ch == 1) ? LDSW1GPISEL : LDSW2GPISEL;
  uint8_t val = (gpio & 0x07) | (inv ? 0x08 : 0x00);
  writeReg(reg, val);
  Serial.print("OK:LDSW");
  Serial.print(ch);
  Serial.print(":GPIO:");
  Serial.println(gpio);
}

// =====================================================
// MAIN CIRCUIT SUPPLY MASTER CONTROL
// =====================================================
void controlMainSupply(const String& target, const String& action, uint16_t cycleMs) {
  auto applyTarget = [&](bool state) {
    if (target == "LDSW1" || target == "LDO1") {
      setLdswEnable(1, state);
    } else if (target == "LDSW2" || target == "LDO2") {
      setLdswEnable(2, state);
    } else if (target == "BUCK1") {
      setBuckEnable(1, state);
    } else if (target == "BUCK2") {
      setBuckEnable(2, state);
    } else if (target == "ALL_LOADS") {
      // Switches off external load rails while preserving BUCK2 (EK default VDDIO)
      setLdswEnable(1, state);
      setLdswEnable(2, state);
      setBuckEnable(1, state);
    }
  };

  if (action == "ON") {
    applyTarget(true);
  } else if (action == "OFF") {
    applyTarget(false);
  } else if (action == "CYCLE") {
    applyTarget(false);
    delay(cycleMs > 0 ? cycleMs : 300);
    applyTarget(true);
  }
  Serial.print("OK:MAIN:");
  Serial.print(target);
  Serial.print(":");
  Serial.println(action);
}

// =====================================================
// LED DRIVERS CONTROL (0..2)
// =====================================================
void setLedMode(uint8_t led_num, uint8_t mode) {
  if (led_num > 2 || mode > 3) return;
  writeReg(LEDDRV0MODESEL + led_num, mode);
  Serial.print("OK:LED");
  Serial.print(led_num);
  Serial.print(":MODE:");
  Serial.println(mode);
}

void setLedState(uint8_t led_num, bool turn_on) {
  if (led_num > 2) return;
  writeReg(LEDDRV0MODESEL + led_num, 0x02); // Ensure Host control mode
  uint16_t setReg = LEDDRV0SET + (led_num * 2);
  uint16_t clrReg = LEDDRV0CLR + (led_num * 2);
  writeReg(turn_on ? setReg : clrReg, 0x01);

  Serial.print("OK:LED");
  Serial.print(led_num);
  Serial.print(":");
  Serial.println(turn_on ? "ON" : "OFF");
}

// =====================================================
// TIMER, WATCHDOG, POF, SHIP / HIBERNATE / RESET
// =====================================================
void setPofConfig(bool enable, bool activeHigh, uint8_t threshIdx) {
  uint8_t val = (enable ? 0x01 : 0x00) | (activeHigh ? 0x02 : 0x00) | ((threshIdx & 0x0F) << 2);
  writeReg(POFCONFIG, val);
  Serial.print("OK:POF:");
  Serial.println(val, HEX);
}

void configureTimer(uint8_t mode, uint8_t fastPrescaler, uint32_t ticks) {
  if (ticks > 0xFFFFFF) ticks = 0xFFFFFF;
  writeReg(TIMERCLR, 0x01);
  writeReg(TIMERCONFIG, (mode & 0x07) | (fastPrescaler ? 0x08 : 0x00));
  writeReg(TIMERHIBYTE, (ticks >> 16) & 0xFF);
  writeReg(TIMERMIDBYTE, (ticks >> 8) & 0xFF);
  writeReg(TIMERLOBYTE, ticks & 0xFF);
  writeReg(TIMERTARGETSTROBE, 0x01);
  Serial.print("OK:TIMER:CFG:");
  Serial.println(ticks);
}

void enterShipMode() {
  if (readReg(VBUSINSTATUS) & 0x01) {
    Serial.println("ERR:SHIPMODE:UNPLUG_J3_VBUS_FIRST");
    return;
  }
  Serial.println("OK:SHIPMODE:ENTERED");
  Serial.flush();
  delay(20);
  writeReg(TASKSHPHLDCFGSTROBE, 0x01);
  writeReg(TASKENTERSHIPMODE, 0x01);
}

void enterHibernateMode(uint32_t seconds) {
  if (seconds < 1) seconds = 5;
  uint32_t ticks = seconds * 62.5f; // 16ms prescaler -> 62.5 ticks/s
  if (ticks > 0xFFFFFF) ticks = 0xFFFFFF;
  configureTimer(4, 0, ticks); // WAKEUPTIMER = 4, 16ms prescaler
  delay(20);
  writeReg(TIMERSET, 0x01);
  writeReg(TASKSHPHLDCFGSTROBE, 0x01);
  Serial.print("OK:HIBERNATE:");
  Serial.println(seconds);
  Serial.flush();
  delay(20);
  writeReg(TASKENTERHIBERNATE, 0x01);
}

// =====================================================
// ADC TELEMETRY READERS (10-bit SAADC)
// =====================================================
float readBatteryVoltage() {
  writeReg(TASKVBATMEASURE, 0x01);
  delay(2);
  uint8_t msb = readReg(ADCVBATRESULTMSB);
  uint8_t lsb = readReg(ADCGP0RESULTLSBS);
  uint16_t adc = ((uint16_t)msb << 2) | (lsb & 0x03);
  return ((float)adc * 5.0f) / 1023.0f;
}

float readVsysVoltage() {
  writeReg(TASKVSYSMEASURE, 0x01);
  delay(2);
  uint8_t msb = readReg(ADCVSYSRESULTMSB);
  uint8_t lsb = readReg(ADCGP0RESULTLSBS);
  uint16_t adc = ((uint16_t)msb << 2) | ((lsb >> 6) & 0x03);
  return ((float)adc * 6.375f) / 1023.0f;
}

float readDieTemperature() {
  writeReg(TASKTEMPMEASURE, 0x01);
  delay(2);
  uint8_t msb = readReg(ADCTEMPRESULTMSB);
  uint8_t lsb = readReg(ADCGP0RESULTLSBS);
  uint16_t code = ((uint16_t)msb << 2) | ((lsb >> 4) & 0x03);
  // Nordic nPM1300 formula: T(C) = 394.67 - code * 0.7926
  return 394.67f - ((float)code * 0.7926f);
}

uint16_t readNtcRaw() {
  writeReg(TASKNTCMEASURE, 0x01);
  delay(2);
  uint8_t msb = readReg(ADCNTCRESULTMSB);
  uint8_t lsb = readReg(ADCGP0RESULTLSBS);
  return ((uint16_t)msb << 2) | ((lsb >> 2) & 0x03);
}

float readVbusVoltage() {
  writeReg(TASKVBUS7MEASURE, 0x01);
  delay(2);
  uint8_t msb = readReg(ADCVBAT3RESULTMSB);
  uint8_t lsb = readReg(ADCGP1RESULTLSBS);
  uint16_t adc = ((uint16_t)msb << 2) | ((lsb >> 6) & 0x03);
  return ((float)adc * 7.5f) / 1023.0f;
}

float readBatteryCurrent() {
  writeReg(ADCIBATMEASEN, 0x01);
  writeReg(TASKVBATMEASURE, 0x01);
  delay(2);

  uint8_t status = readReg(ADCIBATMEASSTATUS);
  uint8_t chargeScale = status & 0x03;
  uint8_t mode = (status >> 2) & 0x03;
  if (status & 0x10) return 0.0f; // Invalid

  uint8_t msb = readReg(ADCVBAT2RESULTMSB);
  uint8_t lsb = readReg(ADCGP1RESULTLSBS);
  uint16_t adc = ((uint16_t)msb << 2) | ((lsb >> 4) & 0x03);

  float fullScaleCurrent = 0.0f;
  if (mode == 3) { // CHARGING
    uint8_t ichgMSB = readReg(BCHGISETMSB);
    uint8_t ichgLSB = readReg(BCHGISETLSB);
    uint16_t setting = ((uint16_t)ichgMSB << 1) | (ichgLSB & 0x01);
    float ichg = setting * 4.0f;
    fullScaleCurrent = ichg * 1.25f;
    if (chargeScale == 0) fullScaleCurrent *= 0.10f;
    else if (chargeScale == 1) fullScaleCurrent *= 0.50f;
  } else if (mode == 1) { // DISCHARGING
    uint8_t dischMSB = readReg(BCHGISETDISCHARGEMSB);
    uint8_t dischLSB = readReg(BCHGISETDISCHARGELSB);
    float dischargeLimit = (dischMSB == 42 && (dischLSB & 0x01) == 0) ? 200.0f : 1000.0f;
    fullScaleCurrent = dischargeLimit * 1.12f;
  } else {
    return 0.0f;
  }

  float current = ((float)adc / 1023.0f) * fullScaleCurrent;
  return (mode == 1) ? -current : current;
}

// =====================================================
// TELEMETRY JSON PACKET STREAMER
// =====================================================
void sendTelemetry() {
  if (!checkNPM1300()) {
    Serial.println("{\"sleep\":1,\"mode\":\"SHIP / ASLEEP (Press SW1)\"}");
    return;
  }
  float vbat    = readBatteryVoltage();
  float ibat    = readBatteryCurrent();
  float vbus    = readVbusVoltage();
  float vsys    = readVsysVoltage();
  float dietemp = readDieTemperature();
  uint16_t ntc  = readNtcRaw();

  float ibus = 0.0f;
  if (vbus > 4.0f) {
    ibus = (ibat > 0) ? ((ibat * vbat / (vbus * 0.88f)) + 12.0f) : 12.0f;
  }

  uint8_t ibatStatus = readReg(ADCIBATMEASSTATUS);
  uint8_t mode       = (ibatStatus >> 2) & 0x03;
  uint8_t chgStatus  = readReg(BCHGCHARGESTATUS);
  uint8_t chgEn      = readReg(BCHGENABLESET);
  uint8_t errReason  = readReg(BCHGERRREASON);
  uint8_t errSensor  = readReg(BCHGERRSENSOR);
  uint8_t ntcStat    = readReg(NTCSTATUS);
  uint8_t dtStat     = readReg(DIETEMPSTATUS);
  uint8_t vbusStat   = readReg(VBUSINSTATUS);
  uint8_t usbcStat   = readReg(USBCDETECTSTATUS);

  uint8_t buckStat   = readReg(BUCKSTATUS);
  uint8_t b1Vout     = readReg(BUCK1VOUTSTATUS);
  uint8_t b2Vout     = readReg(BUCK2VOUTSTATUS);
  uint8_t buckCtrl0  = readReg(BUCKCTRL0);

  uint8_t ldswStat   = readReg(LDSWSTATUS);
  uint8_t ld1Mode    = readReg(LDSW1LDOSEL) & 0x01;
  uint8_t ld2Mode    = readReg(LDSW2LDOSEL) & 0x01;
  uint8_t l1Vout     = readReg(LDSW1VOUTSEL) & 0x1F;
  uint8_t l2Vout     = readReg(LDSW2VOUTSEL) & 0x1F;
  uint8_t ldswCfg    = readReg(LDSWCONFIG);

  uint8_t gpioStat   = readReg(GPIOSTATUS);
  uint8_t shphldStat = readReg(SHPHLDSTATUS) & 0x01;
  uint8_t rstCause   = readReg(RSTCAUSE);
  uint8_t timerStat  = readReg(TIMERSTATUS);
  uint8_t pofCfg     = readReg(POFCONFIG);
  uint8_t ledPack    = (readReg(LEDDRV0MODESEL) & 0x03) |
                       ((readReg(LEDDRV1MODESEL) & 0x03) << 2) |
                       ((readReg(LEDDRV2MODESEL) & 0x03) << 4);

  const char* modeStr = "IDLE / VBUS";
  if (mode == 3) {
    if (chgStatus & 0x08) modeStr = "CHARGING (CC)";
    else if (chgStatus & 0x10) modeStr = "CHARGING (CV)";
    else if (chgStatus & 0x04) modeStr = "TRICKLE CHARGE";
    else if (chgStatus & 0x02) modeStr = "FULL (CHARGED)";
    else modeStr = "CHARGING";
  } else if (mode == 1) {
    modeStr = "DISCHARGING";
  } else if (mode == 2) {
    if (chgStatus & 0x02) modeStr = "FULL (CHARGED)";
    else if (errReason != 0) modeStr = "CHARGER FAULT";
    else if (!(chgEn & 0x01)) modeStr = "CHARGER OFF";
    else modeStr = (vbus > 3.8f) ? "IDLE / VBUS" : "STANDBY";
  }

  Serial.print("{\"vbat\":");     Serial.print(vbat, 3);
  Serial.print(",\"ibat\":");     Serial.print(ibat, 2);
  Serial.print(",\"vbus\":");     Serial.print(vbus, 3);
  Serial.print(",\"ibus\":");     Serial.print(ibus, 1);
  Serial.print(",\"vsys\":");     Serial.print(vsys, 3);
  Serial.print(",\"dietemp\":");  Serial.print(dietemp, 1);
  Serial.print(",\"ntc\":");      Serial.print(ntc);
  Serial.print(",\"mode\":\"");   Serial.print(modeStr);
  Serial.print("\",\"chg_en\":"); Serial.print(chgEn & 0x03);
  Serial.print(",\"chg_stat\":"); Serial.print(chgStatus);
  Serial.print(",\"err\":");      Serial.print(errReason);
  Serial.print(",\"sensor\":");   Serial.print(errSensor);
  Serial.print(",\"ntc_stat\":"); Serial.print(ntcStat);
  Serial.print(",\"dt_stat\":");  Serial.print(dtStat);
  Serial.print(",\"vbus_stat\":");Serial.print(vbusStat);
  Serial.print(",\"usbc\":");     Serial.print(usbcStat);
  Serial.print(",\"vterm\":");    Serial.print(cfgVtermMv);
  Serial.print(",\"ichg\":");     Serial.print(cfgChargeMa);
  Serial.print(",\"ilim\":");     Serial.print(cfgVbusIlimMa);
  Serial.print(",\"buck_stat\":");Serial.print(buckStat);
  Serial.print(",\"b1_mv\":");    Serial.print(1000 + (b1Vout & 0x1F) * 100);
  Serial.print(",\"b2_mv\":");    Serial.print(1000 + (b2Vout & 0x1F) * 100);
  Serial.print(",\"buck_c0\":");  Serial.print(buckCtrl0);
  Serial.print(",\"ldsw_stat\":");Serial.print(ldswStat);
  Serial.print(",\"ld1_ldo\":");  Serial.print(ld1Mode);
  Serial.print(",\"ld2_ldo\":");  Serial.print(ld2Mode);
  Serial.print(",\"l1_mv\":");    Serial.print(1000 + l1Vout * 100);
  Serial.print(",\"l2_mv\":");    Serial.print(1000 + l2Vout * 100);
  Serial.print(",\"ldsw_cfg\":"); Serial.print(ldswCfg);
  Serial.print(",\"gpio\":");     Serial.print(gpioStat);
  Serial.print(",\"shphld\":");   Serial.print(shphldStat);
  Serial.print(",\"rst\":");      Serial.print(rstCause);
  Serial.print(",\"tmr\":");      Serial.print(timerStat);
  Serial.print(",\"pof\":");      Serial.print(pofCfg);
  Serial.print(",\"leds\":");     Serial.print(ledPack);
  Serial.print(",\"btn_ctrl\":"); Serial.print(cfgButtonControl ? 1 : 0);
  Serial.println("}");
}

// =====================================================
// SERIAL COMMAND PARSER
// =====================================================
int getFieldInt(const String& s, int idx, const String& sep = ":") {
  int start = 0;
  for (int i = 0; i < idx; i++) {
    int pos = s.indexOf(sep, start);
    if (pos < 0) return -1;
    start = pos + sep.length();
  }
  int end = s.indexOf(sep, start);
  String sub = (end < 0) ? s.substring(start) : s.substring(start, end);
  return sub.toInt();
}

String getFieldStr(const String& s, int idx, const String& sep = ":") {
  int start = 0;
  for (int i = 0; i < idx; i++) {
    int pos = s.indexOf(sep, start);
    if (pos < 0) return "";
    start = pos + sep.length();
  }
  int end = s.indexOf(sep, start);
  return (end < 0) ? s.substring(start) : s.substring(start, end);
}

void parseSerialCommand(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;

  if (cmd == "GET:STATUS" || cmd == "STATUS") {
    sendTelemetry();
  }
  // --- VBUS / SYSREG ---
  else if (cmd.startsWith("SET:VBUS:ILIM:")) {
    setVbusInputLimit(getFieldInt(cmd, 3));
  } else if (cmd.startsWith("SET:VBUS:SUSPEND:")) {
    setVbusSuspend(getFieldInt(cmd, 3) != 0);
  }
  // --- CHARGER ---
  else if (cmd == "SET:CHG:ENABLE") {
    setChargerEnable(true);
  } else if (cmd == "SET:CHG:DISABLE") {
    setChargerEnable(false);
  } else if (cmd == "SET:CHG:RESTART") {
    restartCharger();
  } else if (cmd.startsWith("SET:CHG:CURRENT:")) {
    setChargeCurrent(getFieldInt(cmd, 3));
  } else if (cmd.startsWith("SET:CHG:VTERM:")) {
    setTerminationVoltage(getFieldInt(cmd, 3));
  } else if (cmd.startsWith("SET:CHG:TRICKLE:")) {
    uint8_t sel = (getFieldInt(cmd, 3) == 2500) ? 1 : 0;
    writeReg(BCHGVTRICKLESEL, sel);
    Serial.print("OK:CHG:TRICKLE:"); Serial.println(sel ? 2500 : 2900);
  } else if (cmd.startsWith("SET:CHG:ITERM:")) {
    uint8_t sel = (getFieldInt(cmd, 3) == 20) ? 1 : 0;
    writeReg(BCHGITERMSEL, sel);
    Serial.print("OK:CHG:ITERM:"); Serial.println(sel ? 20 : 10);
  } else if (cmd.startsWith("SET:CHG:DISCH:")) {
    setDischargeLimit(getFieldInt(cmd, 3));
  } else if (cmd.startsWith("SET:CHG:NTC:")) {
    cfgNtcEnabled = (getFieldInt(cmd, 3) != 0);
    applyChargerSettings();
    Serial.print("OK:CHG:NTC:"); Serial.println(cfgNtcEnabled ? 1 : 0);
  } else if (cmd.startsWith("SET:CHG:RECHARGE:")) {
    cfgRechargeEn = (getFieldInt(cmd, 3) != 0);
    applyChargerSettings();
    Serial.print("OK:CHG:RECHARGE:"); Serial.println(cfgRechargeEn ? 1 : 0);
  } else if (cmd.startsWith("SET:CHG:LOWBAT:")) {
    cfgLowBatChg = (getFieldInt(cmd, 3) != 0);
    applyChargerSettings();
    Serial.print("OK:CHG:LOWBAT:"); Serial.println(cfgLowBatChg ? 1 : 0);
  } else if (cmd == "SET:CHG:CLRERR") {
    clearChargerErrors();
    Serial.println("OK:CHG:CLRERR");
  }
  // --- BUCK 1 & 2 ---
  else if (cmd.startsWith("SET:BUCK1:") || cmd.startsWith("SET:BUCK2:")) {
    uint8_t b = (cmd.charAt(8) == '1') ? 1 : 2;
    String sub = getFieldStr(cmd, 2);
    if (sub == "ENABLE") setBuckEnable(b, true);
    else if (sub == "DISABLE") setBuckEnable(b, false);
    else if (sub == "VOUT") setBuckVoltage(b, getFieldInt(cmd, 3), false);
    else if (sub == "VRET") setBuckVoltage(b, getFieldInt(cmd, 3), true);
    else if (sub == "MODE") setBuckMode(b, getFieldStr(cmd, 3));
    else if (sub == "PD") setBuckPulldown(b, getFieldInt(cmd, 3) != 0);
    else if (sub == "GPIO") {
      setBuckGpioCtrl(b, getFieldStr(cmd, 3), getFieldInt(cmd, 4), getFieldInt(cmd, 5) != 0);
    }
  }
  // --- LOAD SWITCH / LDO 1 & 2 (Supports both SET:LDSW1:... and SET:LDO1:...) ---
  else if (cmd.startsWith("SET:LDSW1:") || cmd.startsWith("SET:LDSW2:") ||
           cmd.startsWith("SET:LDO1:")  || cmd.startsWith("SET:LDO2:")) {
    bool isLdoPrefix = cmd.startsWith("SET:LDO");
    uint8_t ch = isLdoPrefix ? ((cmd.charAt(7) == '1') ? 1 : 2)
                             : ((cmd.charAt(8) == '1') ? 1 : 2);
    String sub = getFieldStr(cmd, 2);
    if (isLdoPrefix && (sub == "ENABLE")) setLdswType(ch, true);
    if (sub == "ENABLE") setLdswEnable(ch, true);
    else if (sub == "DISABLE") setLdswEnable(ch, false);
    else if (sub == "VOUT") setLdswVoltage(ch, getFieldInt(cmd, 3));
    else if (sub == "TYPE") setLdswType(ch, getFieldStr(cmd, 3) == "LDO");
    else if (sub == "SS") setLdswSoftStart(ch, getFieldInt(cmd, 3));
    else if (sub == "DISCH") setLdswActiveDischarge(ch, getFieldInt(cmd, 3) != 0);
    else if (sub == "GPIO") setLdswGpioCtrl(ch, getFieldInt(cmd, 3), getFieldInt(cmd, 4) != 0);
  }
  // --- MAIN CIRCUIT MASTER SUPPLY ---
  else if (cmd.startsWith("SET:MAIN:")) {
    String target = getFieldStr(cmd, 2);
    String action = getFieldStr(cmd, 3);
    int ms = getFieldInt(cmd, 4);
    controlMainSupply(target, action, ms > 0 ? (uint16_t)ms : 300);
  }
  // --- LED DRIVERS ---
  else if (cmd.startsWith("SET:LED:")) {
    uint8_t led = getFieldInt(cmd, 2);
    String arg = getFieldStr(cmd, 3);
    if (arg == "MODE") setLedMode(led, getFieldInt(cmd, 4));
    else if (arg == "ON") setLedState(led, true);
    else if (arg == "OFF") setLedState(led, false);
  }
  // --- GPIO 0..4 ---
  else if (cmd.startsWith("SET:GPIO:")) {
    uint8_t pin = getFieldInt(cmd, 2);
    String arg = getFieldStr(cmd, 3);
    if (arg == "CFG") {
      setGpioConfig(pin, getFieldInt(cmd, 4), getFieldInt(cmd, 5),
                    getFieldInt(cmd, 6), getFieldInt(cmd, 7),
                    getFieldInt(cmd, 8), getFieldInt(cmd, 9));
    } else if (arg == "OUT") {
      bool hi = (getFieldStr(cmd, 4) == "HIGH" || getFieldInt(cmd, 4) == 1);
      setGpioConfig(pin, hi ? 8 : 9, 1, 0, 0, 0, 0);
    } else if (arg == "INPUT") {
      setGpioConfig(pin, 0, 0, 1, 0, 0, 1);
    }
  }
  // --- POF, TIMER / WDT, SHPHLD, RESET, SHIP, HIBERNATE ---
  else if (cmd.startsWith("SET:POF:")) {
    setPofConfig(getFieldInt(cmd, 2) != 0, getFieldInt(cmd, 3) != 0, getFieldInt(cmd, 4));
  } else if (cmd.startsWith("SET:TIMER:CFG:")) {
    configureTimer(getFieldInt(cmd, 3), getFieldInt(cmd, 4), (uint32_t)getFieldInt(cmd, 5));
  } else if (cmd == "SET:TIMER:START") {
    writeReg(TIMERSET, 0x01); Serial.println("OK:TIMER:START");
  } else if (cmd == "SET:TIMER:STOP") {
    writeReg(TIMERCLR, 0x01); Serial.println("OK:TIMER:STOP");
  } else if (cmd == "SET:TIMER:KICK") {
    writeReg(WATCHDOGKICK, 0x01); Serial.println("OK:TIMER:KICK");
  } else if (cmd.startsWith("SET:BOOTMON:")) {
    writeRegBits(SCRATCH0, 0x01, getFieldInt(cmd, 2) ? 0x01 : 0x00);
    Serial.println("OK:BOOTMON");
  } else if (cmd.startsWith("SET:SHPHLD:")) {
    writeReg(SHPHLDCONFIG, getFieldInt(cmd, 2) & 0x07);
    uint8_t lp = (getFieldInt(cmd, 3) ? 0x01 : 0x00) | (getFieldInt(cmd, 4) ? 0x02 : 0x00);
    writeReg(LPRESETCONFIG, lp);
    writeReg(TASKSHPHLDCFGSTROBE, 0x01);
    Serial.println("OK:SHPHLD:CFG");
  } else if (cmd == "SET:SHIPMODE") {
    enterShipMode();
  } else if (cmd.startsWith("SET:HIBERNATE:")) {
    enterHibernateMode((uint32_t)getFieldInt(cmd, 2));
  } else if (cmd == "SET:SWRESET") {
    Serial.println("OK:SWRESET"); Serial.flush(); delay(20);
    writeReg(TASKSWRESET, 0x01);
  } else if (cmd == "SET:ERR:CLEAR") {
    writeReg(TASKCLRERRLOG, 0x01);
    Serial.println("OK:ERR:CLEARED");
  } else if (cmd.startsWith("SET:BTNCTRL:")) {
    cfgButtonControl = (getFieldInt(cmd, 2) != 0);
    Serial.print("OK:BTNCTRL:");
    Serial.println(cfgButtonControl ? 1 : 0);
  }
  // --- RAW REGISTER PEEK / POKE ---
  else if (cmd.startsWith("REG:READ:")) {
    uint16_t addr = (uint16_t)strtol(getFieldStr(cmd, 2).c_str(), nullptr, 16);
    uint8_t val = readReg(addr);
    Serial.print("OK:REG:0x"); Serial.print(addr, HEX);
    Serial.print(":0x"); if (val < 16) Serial.print("0");
    Serial.println(val, HEX);
  } else if (cmd.startsWith("REG:WRITE:")) {
    uint16_t addr = (uint16_t)strtol(getFieldStr(cmd, 2).c_str(), nullptr, 16);
    uint8_t val = (uint8_t)strtol(getFieldStr(cmd, 3).c_str(), nullptr, 16);
    bool ok = writeReg(addr, val);
    Serial.print(ok ? "OK:REGW:0x" : "ERR:REGW:0x");
    Serial.print(addr, HEX); Serial.print(":0x"); Serial.println(val, HEX);
  } else {
    Serial.print("ERR:UNKNOWN_COMMAND:");
    Serial.println(cmd);
  }
}

// =====================================================
// AUTO-START & SETUP / LOOP
// =====================================================
void autoStartCharging() {
  initGPIOs();
  applyChargerSettings();
  clearChargerErrors();
  writeReg(BCHGENABLECLR, 0x03);
  delay(25);
  writeReg(BCHGENABLESET, cfgCoolFullCur ? 0x03 : 0x01);
}

unsigned long lastTelemetryTime = 0;
unsigned long lastBtnPollTime   = 0;
bool lastVbusPresent            = false;
bool pmicOnline                 = false;
uint8_t prevBtnState            = 0x07; // Bits 0..2 = GPIO0..2 (1 = Released)
unsigned long btnDownMs[3]      = {0, 0, 0};
bool btnLongFired[3]            = {false, false, false};

uint16_t nextVoltageStep(uint16_t curMv, const uint16_t* steps, uint8_t count) {
  for (uint8_t i = 0; i < count; i++) {
    if (curMv < steps[i]) return steps[i];
  }
  return steps[0];
}

void initPmicDefaults() {
  // Force SW control for BUCK1 (1.8V) & BUCK2 (3.0V -> EK VDDIO)
  writeReg(BUCK1NORMVOUT, encodeVout100mV(1800));
  writeReg(BUCK2NORMVOUT, encodeVout100mV(3000));
  writeReg(BUCKSWCTRLSEL, 0x03);
  writeReg(BUCKPWMCTRL, 0x00);
  writeReg(BUCKCTRL0, 0x00);
  writeReg(BUCK1PWMCLR, 0x01);
  writeReg(BUCK2PWMCLR, 0x01);
  writeReg(BUCK1ENASET, 0x01);
  writeReg(BUCK2ENASET, 0x01);

  // Enable automatic IBAT measurement
  writeReg(ADCIBATMEASEN, 0x01);

  autoStartCharging();

  lastVbusPresent = (readReg(VBUSINSTATUS) & 0x01) != 0;
  prevBtnState = readReg(GPIOSTATUS) & 0x07;
  for (uint8_t i = 0; i < 3; i++) btnLongFired[i] = false;
}

void handleEkButtons() {
  if (!cfgButtonControl) return;
  if (millis() - lastBtnPollTime < 30) return;
  lastBtnPollTime = millis();

  uint8_t rawGpio = 0x07;
  if (!readRegSafe(GPIOSTATUS, rawGpio)) {
    // PMIC is asleep (Ship/Hibernate) or disconnected: reset button tracking safely
    prevBtnState = 0x07;
    for (uint8_t i = 0; i < 3; i++) btnLongFired[i] = false;
    return;
  }

  uint8_t cur = rawGpio & 0x07;
  static const uint16_t b1Steps[] = {1000, 1200, 1500, 1800, 2500, 3000, 3300};
  static const uint16_t b2Steps[] = {1800, 2500, 3000, 3300}; // Keeps VDDIO >= 1.8V safe for I2C

  for (uint8_t pin = 0; pin < 3; pin++) {
    bool wasHigh = (prevBtnState >> pin) & 0x01;
    bool isHigh  = (cur >> pin) & 0x01;

    if (wasHigh && !isHigh) {
      btnDownMs[pin] = millis();
      btnLongFired[pin] = false;
    } else if (!isHigh && !btnLongFired[pin] && (millis() - btnDownMs[pin] >= 1000)) {
      btnLongFired[pin] = true;
      if (pin == 0) { // Long press SW2: Toggle BUCK1 ON/OFF
        bool b1On = (readReg(BUCKSTATUS) & 0x04) != 0;
        setBuckEnable(1, !b1On);
      } else if (pin == 1) { // Long press SW3: Toggle LDSW1 Load Switch <-> LDO
        bool isLdo = (readReg(LDSW1LDOSEL) & 0x01) != 0;
        setLdswType(1, !isLdo);
      } else if (pin == 2) { // Long press SW4: Toggle LDSW2 ON/OFF
        bool ld2On = (readReg(LDSWSTATUS) & 0x0C) != 0;
        setLdswEnable(2, !ld2On);
      }
      sendTelemetry();
    } else if (!wasHigh && isHigh) {
      if (!btnLongFired[pin] && (millis() - btnDownMs[pin] >= 40)) {
        if (pin == 0) { // Short press SW2: Cycle BUCK1 Voltage
          uint16_t curMv = 1000 + (readReg(BUCK1VOUTSTATUS) & 0x1F) * 100;
          setBuckVoltage(1, nextVoltageStep(curMv, b1Steps, 7), false);
        } else if (pin == 1) { // Short press SW3: Toggle Main Circuit Supply (LDSW1)
          bool ld1On = (readReg(LDSWSTATUS) & 0x03) != 0;
          setLdswEnable(1, !ld1On);
        } else if (pin == 2) { // Short press SW4: Cycle BUCK2 Voltage (>=1.8V safe)
          uint16_t curMv = 1000 + (readReg(BUCK2VOUTSTATUS) & 0x1F) * 100;
          setBuckVoltage(2, nextVoltageStep(curMv, b2Steps, 4), false);
        }
        sendTelemetry();
      }
    }
  }
  prevBtnState = cur;
}

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);
  Wire.setClock(100000);
  delay(400);

  if (!checkNPM1300()) {
    Serial.println("{\"sleep\":1,\"mode\":\"SHIP / ASLEEP (Press SW1)\"}");
    pmicOnline = false;
    return;
  }

  initPmicDefaults();
  pmicOnline = true;
}

void loop() {
  bool nowOnline = checkNPM1300();
  if (nowOnline && !pmicOnline) {
    delay(20);
    Serial.println("INFO:PMIC_WOKE_UP");
    initPmicDefaults();
    pmicOnline = true;
  } else if (!nowOnline) {
    pmicOnline = false;
  }

  if (pmicOnline) {
    uint8_t vbusStat = readReg(VBUSINSTATUS);
    bool currentVbusPresent = (vbusStat & 0x01) != 0;
    if (currentVbusPresent && !lastVbusPresent) {
      autoStartCharging();
    }
    lastVbusPresent = currentVbusPresent;

    handleEkButtons();
  }

  while (Serial.available() > 0) {
    String incomingCmd = Serial.readStringUntil('\n');
    parseSerialCommand(incomingCmd);
  }

  if (millis() - lastTelemetryTime >= 1000) {
    lastTelemetryTime = millis();
    sendTelemetry();
  }
}
