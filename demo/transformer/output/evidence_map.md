# 证据映射

- 参数 1：learning_rate=3e-3（来源 config，定位 `config.yaml:3 lr: 3e-3`）
- 参数 2：weight_decay=0.05（来源 config，定位 `config.yaml:4 weight_decay: 0.05`）
- 参数 3：batch_size=512（来源 config，定位 `config.yaml:5 batch_size: 512`）
- 参数 4：epochs=30（来源 config，定位 `config.yaml:6 epochs: 30`）
- 参数 5：warmup_epochs=5（来源 config，定位 `config.yaml:7 warmup_epochs: 5`）
- 参数 6：seed=42（来源 config，定位 `config.yaml:8 seed: 42`）
- 参数 7：optimizer=adamw（来源 config，定位 `config.yaml:9 optimizer: adamw`）

## 命令
- `python train.py --config config.yaml --batch-size 512`

## 缺口与人工确认项
- [material_missing] train/val/test split ratio（状态 pending）：在扫描的 3 个文件 config.yaml/train_log.txt/data.md 中未找到划分比例，需作者确认
- [material_missing] baseline comparison（状态 pending）：材料未提供对照实验（baseline）信息，无法比较不同模型/配置
- [material_missing] software environment (framework/version)（状态 pending）：材料未提供软件框架及版本号，需作者确认