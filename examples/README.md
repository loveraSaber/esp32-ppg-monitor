# 公开房颤 PPG 示例

示例数据来自 [MIMIC PERform AF 数据集](https://zenodo.org/records/15906524)的 `MIMIC_PERform_1_min_AF.mat`。该记录的 `fix.af_status=1`，原始指尖 PPG 采样率为 125 Hz。数据集采用 [ODbL 1.0 许可](https://opendatacommons.org/licenses/odbl/1-0/)；原始资料和署名信息见数据集页面及 MAT 文件的 `license` 字段。

如本目录没有 MAT 文件，请从 [Zenodo 下载](https://zenodo.org/records/15906524/files/MIMIC_PERform_1_min_AF.mat?download=1)并保存为 `examples/MIMIC_PERform_1_min_AF.mat`。在项目根目录运行：

```powershell
python examples/run_af_example.py
```

脚本读取 0–25 秒和 25–50 秒两个片段，插值为 25 Hz，并分别按原方向和反方向线性映射到未触顶的模拟 IR 数值，然后调用 `/api/analyze` 对应的分析函数。当前后端也对输入 IR 反相；这里展示两种方向是为了检验模型对此的敏感性，**不证明哪一种与 MAX30102 或训练数据的物理方向一致**。在这段记录中，原方向被模型判为“较差、无法判断”，反方向被判为“良好、疑似房颤”。不能凭模型输出选择方向。模拟数值不代表 MAX30102 实测光强；原始标签和模型预测应分别理解。
