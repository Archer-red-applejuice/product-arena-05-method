# 方法与实验章节（demo 成稿示例）

> 本文件由 `method.py export` 渲染，仅作结构示例；真实运行时代入实际材料。

## 1. 步骤

| id | 输入 | 操作 | 输出 | 判断条件 |
|-|-|-|-|-|
| s1 | configs/vit_base.yaml + ImageNet-1k | 加载 ViT-Base 预训练权重 | 初始化模型 | 无 |
| s2 | 训练集 | 30 epoch 微调，AdamW | 训练 loss 曲线 | loss 未收敛则调大 lr |

## 2. 实验设置

- 训练：30 epoch，batch 512，AdamW；验证：每 epoch val Top-1；测试：test 集最终一次。
- 硬件：8×NVIDIA A100 80G；软件：PyTorch 2.1.0 + timm 0.9.12；环境：CUDA 12.1。
- 随机种子 42，重复 3 次。

## 3. 参数表

| name | value | unit | target | source | quote |
|-|-|-|-|-|-|
| learning_rate | 3e-3 | | optimizer | config | configs/vit_base.yaml: lr=3e-3 |
| weight_decay | 0.05 | | optimizer | config | configs/vit_base.yaml: weight_decay=0.05 |
| batch_size | 512 | | data_loader | config | configs/vit_base.yaml: batch_size=512 |
| epochs | 30 | | trainer | config | configs/vit_base.yaml: epochs=30 |
| warmup_epochs | 5 | | scheduler | config | configs/vit_base.yaml: warmup_epochs=5 |
| seed | 42 | | global | config | configs/vit_base.yaml: seed=42 |

## 4. 数据集

- ImageNet-1k（ILSVRC2012）：train 1281167 / val 50000；预处理 224×224 随机裁剪+水平翻转；官方 train/val 划分，种子 42；train 训练、val 验证与选参。

## 5. 对照实验

- ResNet-50（timm rw 预训练），同为 30 epoch 微调、同预算 8×A100、同 batch 512；指标 Top-1/Top-5，报告 3 次均值±标准差。

## 6. 复现与限制

- 复现：commit abc1234；requirements.txt；`python train.py --config configs/vit_base.yaml`；ImageNet 官方获取。
- 限制：当类别数从 1000 扩展到 100 万级且无分布式训练时，ViT-Base 单卡内存不足（仅 ImageNet-1k 1000 类微调场景）。

## 缺口

- test 集 Top-5 具体数值：material_missing（日志仅记录 Top-1），待作者确认。
