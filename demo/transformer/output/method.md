# 方法与实验章节

## 1. 方法步骤
- **S1** 输入：ImageNet-1k 数据集（data.md:3）；操作：加载训练/验证集；输出：训练样本；判断条件：训练集 1281167 / 验证集 50000
- **S2** 输入：训练样本；操作：ResNet-50 前向 + AdamW 反向（config.yaml:2,9）；输出：模型权重；判断条件：epoch 达到 30（config.yaml:6）
- **S3** 输入：模型权重；操作：训练观测（train_log.txt:4-5）；输出：loss / top-1；判断条件：loss 2.31→1.98、top-1 81.4→83.2

## 2. 实验设置
- **训练**：30 epoch（config.yaml:6），loss 2.31→1.98、top-1 81.4→83.2（train_log.txt:4-5）
- **验证**：验证集 50000 张（data.md:3）
- **测试**：未报告
- **硬件**：GPU (cuda:0)（train_log.txt:2）
- **软件**：未报告
- **运行环境**：未报告
- **随机种子**：42（config.yaml:8）
- **重复次数**：未报告

## 3. 参数表

| 参数 | 取值 | 单位 | 作用对象 | 来源 | 引用 |
|-|-|-|-|-|-|
| learning_rate | 3e-3 |  | optimizer | config | config.yaml:3 lr: 3e-3 |
| weight_decay | 0.05 |  | optimizer | config | config.yaml:4 weight_decay: 0.05 |
| batch_size | 512 |  | training | config | config.yaml:5 batch_size: 512 |
| epochs | 30 |  | training | config | config.yaml:6 epochs: 30 |
| warmup_epochs | 5 |  | scheduler | config | config.yaml:7 warmup_epochs: 5 |
| seed | 42 |  | training | config | config.yaml:8 seed: 42 |
| optimizer | adamw |  | training | config | config.yaml:9 optimizer: adamw |

## 4. 数据集与划分
- **ImageNet-1k (ILSVRC-2012)**：版本 v1.0；规模 1281167 train / 50000 val；预处理 未报告；划分 ；随机种子 42；用途 train+val

## 5. 对照实验

## 6. 复现与限制
- 代码版本：未报告；环境：未报告；数据获取：ILSVRC-2012 数据集（data.md:3）
- 命令：`python train.py --config config.yaml --batch-size 512`
- 限制：仅在 cuda:0 单卡上训练（train_log.txt:2），未报告多卡或其他硬件（适用范围：single-GPU only；来源：log）