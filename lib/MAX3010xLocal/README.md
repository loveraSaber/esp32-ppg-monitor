# MAX3010x local library

Based on SparkFun MAX3010x Pulse and Proximity Sensor Library 1.1.2, licensed under MIT; see `LICENSE.md` and the [upstream repository](https://github.com/sparkfun/SparkFun_MAX3010x_Sensor_Library).

Local change: `MAX30105.h` increases `STORAGE_SIZE` from 4 to 64 so that a burst of up to 32 samples from the MAX30102 hardware FIFO can be held in the ESP32 software ring before the application drains it. The project uses this local copy instead of the PlatformIO registry dependency.
