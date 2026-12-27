#include <Arduino.h>
#include <Wire.h>
#include <MAX30105.h>
#include <spo2_algorithm.h>
#include "config.h"

MAX30105 sensor;
constexpr int WINDOW = 100;
constexpr uint32_t FINGER_THRESHOLD = 50000;
// Match the local SparkFun library's STORAGE_SIZE in lib/MAX3010xLocal.
constexpr uint16_t SOFTWARE_RING_SIZE = 64;
uint32_t irBuffer[WINDOW] = {};
uint32_t redBuffer[WINDOW] = {};
int count = 0;
int sinceCalculation = 0;
uint32_t sampleId = 0;
int32_t spo2 = 0, heartRate = 0;
bool spo2Valid = false, heartRateValid = false, sensorOk = false, finger = false;
bool address57Found = false;
int i2cDeviceCount = 0;
unsigned long lastStatusAt = 0;
uint32_t softwareOverrunTotal = 0;

void scanI2c() {
  i2cDeviceCount = 0;
  address57Found = false;
  for (uint8_t address = 1; address < 127; ++address) {
    Wire.beginTransmission(address);
    if (Wire.endTransmission() == 0) {
      ++i2cDeviceCount;
      if (address == 0x57) address57Found = true;
    }
  }
}

void sendReading(uint32_t ir, uint32_t red) {
  Serial.printf("{\"sensor_ok\":%s,\"i2c_0x57\":%s,\"i2c_count\":%d,\"finger\":%s,\"spo2\":%ld,\"spo2_valid\":%s,\"heart_rate\":%ld,\"heart_rate_valid\":%s,\"ir\":%lu,\"red\":%lu,\"sample_id\":%lu,\"uptime_ms\":%lu,\"continuity_protocol\":3,\"software_overrun_total\":%lu}\n",
    sensorOk ? "true" : "false", address57Found ? "true" : "false", i2cDeviceCount,
    finger ? "true" : "false", (long)spo2,
    spo2Valid ? "true" : "false", (long)heartRate,
    heartRateValid ? "true" : "false", (unsigned long)ir,
    (unsigned long)red, (unsigned long)sampleId, (unsigned long)millis(),
    (unsigned long)softwareOverrunTotal);
}

void setup() {
  Serial.begin(115200);
  Wire.begin(SENSOR_SDA, SENSOR_SCL);
  scanI2c();
  sensorOk = sensor.begin(Wire, I2C_SPEED_STANDARD);
  if (sensorOk) {
    sensor.setup(60, 4, 2, 100, 411, 4096);
    sensor.setPulseAmplitudeGreen(0);
  }
  sendReading(0, 0);
}

void loop() {
  if (!sensorOk) {
    if (millis() - lastStatusAt >= 1000) {
      lastStatusAt = millis();
      scanI2c();
      sensorOk = sensor.begin(Wire, I2C_SPEED_STANDARD);
      if (sensorOk) { sensor.setup(60, 4, 2, 100, 411, 4096); sensor.setPulseAmplitudeGreen(0); }
      sendReading(0, 0);
    }
    delay(10);
    return;
  }
  const uint16_t fetched = sensor.check();
  const bool softwareLoss = fetched >= SOFTWARE_RING_SIZE;
  if (softwareLoss) ++softwareOverrunTotal;
  if (softwareLoss) {
    count = 0;
    sinceCalculation = 0;
    spo2Valid = false;
    heartRateValid = false;
  }
  while (sensor.available()) {
    uint32_t ir = sensor.getFIFOIR();
    uint32_t red = sensor.getFIFORed();
    sensor.nextSample();
    ++sampleId;
    finger = ir > FINGER_THRESHOLD;
    if (!finger) {
      count = 0; sinceCalculation = 0; spo2Valid = false; heartRateValid = false;
    } else {
      if (count < WINDOW) {
        irBuffer[count] = ir; redBuffer[count] = red; ++count;
      } else {
        memmove(irBuffer, irBuffer + 1, (WINDOW - 1) * sizeof(uint32_t));
        memmove(redBuffer, redBuffer + 1, (WINDOW - 1) * sizeof(uint32_t));
        irBuffer[WINDOW - 1] = ir; redBuffer[WINDOW - 1] = red;
      }
      if (count == WINDOW && ++sinceCalculation >= 25) {
        int8_t sv = 0, hv = 0;
        maxim_heart_rate_and_oxygen_saturation(irBuffer, WINDOW, redBuffer,
          &spo2, &sv, &heartRate, &hv);
        spo2Valid = sv && spo2 >= 70 && spo2 <= 100;
        heartRateValid = hv && heartRate >= 30 && heartRate <= 220;
        sinceCalculation = 0;
      }
    }
    sendReading(ir, red);
  }
}
