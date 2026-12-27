# ESP32-C3 + MAX30102 串口 PPG 网页

ESP32-C3 通过 USB 串口发送 MAX30102 的红光、红外光采样及心率、血氧估算。电脑浏览器用 Web Serial 直接读取串口；本机 Python 服务运行 DeepBeat 模型。无需 Wi-Fi 或云服务。

## 接线

| MAX30102 | ESP32-C3 示例引脚 |
| --- | --- |
| VIN / VCC | 3V3（先确认模块标注与供电要求） |
| GND | GND |
| SDA | GPIO4 |
| SCL | GPIO5 |
| INT | 不接 |

若你的开发板没有引出 GPIO4/5，可在 `include/config.h` 改为可用的引脚。

## 启动

从 GitHub 获取项目时请包含 DeepBeat 子模块：

```powershell
git clone --recurse-submodules https://github.com/loveraSaber/esp32-ppg-monitor.git
cd esp32-ppg-monitor
Copy-Item include/config.example.h include/config.h
```

若已经克隆但缺少 `models/deepbeat/deepbeat.h5`，在项目目录执行 `git submodule update --init --recursive`。

1. 用 VS Code 打开本项目，在 PlatformIO 中执行 **Build** 和 **Upload**。
2. 关闭 PlatformIO 的 **Serial Monitor**；一个串口不能同时被监视器和网页占用。
3. 在项目目录运行 `python -m pip install -r requirements-model.txt` 安装 FastAPI、Uvicorn 和模型依赖（首次运行需要）。
4. 运行 `python app.py` 启动本机 FastAPI 服务，等待看到本地服务地址。接口文档位于 `http://127.0.0.1:8000/api/docs`。
5. 在 Chrome 或 Edge 打开 `http://127.0.0.1:8000`，点击 **连接串口**，选择 ESP32-C3 的 COM 端口（例如 COM9）。
6. 将手指放在传感器上，保持静止。首次心率、血氧估算需要约 100 个样本；DeepBeat 会在连续采集 30 秒后分析最后 25 秒的红外 PPG。每次只分析一次；如需再次分析，点击网页上的 **重新测量**。

如果之前运行了 `python -m http.server 8000 --directory web`，先在那个终端按 `Ctrl+C`，否则端口 8000 会被占用。网页必须由本机服务提供；请勿直接双击 HTML 文件。若浏览器显示串口忙，请关闭 PlatformIO 串口监视器和其他占用该 COM 端口的程序。若换了 USB 端口，COM 编号可能变化。

若想用公开的房颤标注 PPG 数据试运行模型，可查看 [示例说明](examples/README.md)，并执行 `python examples/run_af_example.py`。该脚本输出接口分析结果，无需连接开发板。

串口输出每行一个 JSON 对象，波特率 115200。模型只在当前电脑上运行，采样不会上传云端。血氧和心率使用 [SparkFun MAX3010x 库](https://github.com/sparkfun/SparkFun_MAX3010x_Sensor_Library)附带的 Maxim 参考算法估算。DeepBeat 使用 `models/deepbeat/deepbeat.h5`，输出信号质量和房颤分类；只有质量判定为“良好”时页面才显示房颤筛查结果。预处理目前会对 MAX30102 IR 波形反相，但尚未独立验证该方向与模型训练数据的约定一致。页面会展示三档质量分数，并可下载本次 25 秒 PPG CSV 供检查。传感器与论文训练设备不同，未经本设备验证；项目仅供实验，不可用于诊断、排除疾病或医疗决策。

页面另显示 MAX30102 的原始 IR、RED ADC 数值和最近约 8 秒的原始波形。血氧与心率各有最近 60 秒的估算值趋势图；无效读数显示为断线。趋势图是板端算法的输出变化，不是独立测得的血氧光学波形或 ECG 波形。

样本连续性区域统计本次串口连接收到的样本、编号跳号和时间间隔异常。当前固件发送 `continuity_protocol: 3` 和 `software_overrun_total`（SparkFun 库内缓冲覆盖事件数）；采集中的跳号或库内覆盖会重启 30 秒窗口，后端也会拒绝包含这些异常的 25 秒窗口。先前固件输出的 `fifo_overflow_total` 与连续 25 Hz 实测数据矛盾，尚未可靠核实，因此页面和后端不再用它判断丢样，并明确标注“芯片 FIFO 未验证”。时间戳记录于板端处理样本时，并非每次光学转换的硬件时间戳；时间间隔只作诊断显示。模型窗口按 `sample_id` 连续的 751 组收集，最后 626 组作为标称 25 Hz 输入。项目使用 `lib/MAX3010xLocal` 内的 SparkFun 库副本，把软件环形缓冲扩大到 64 个位置；修改说明和原始 MIT 许可见该目录。下载的 PPG CSV 附带样本编号和库内覆盖计数，便于复查。使用这些新检查须重新 **Build** 和 **Upload** 固件，然后刷新网页。
