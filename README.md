# Quality Caliber Bridge

质控指标口径对账工具 —— 医院多系统指标一致性校验与科室会签文档生成。

## 产品定位

帮助信息科数据组和质控办快速完成 **HIS / 质控系统 / 临床路径 / 医保** 四个数据源的指标口径对账，输出科室会签版 Word 文档，将原本需要 2 人天的手工对账工作缩短至 20 分钟。

## 核心功能

- **四源 CSV 读取**：HIS、质控系统、临床路径、医保四个数据源独立解析与字段标准化
- **口径映射规则引擎**：基于 YAML DSL 的可配置规则，支持多对多字段映射与聚合方式冲突检测
- **差异百分比计算**：自动计算各源间差异，阈值（默认 5%）以上标红
- **台账对照表 CSV 输出**：10 字段标准格式，便于归档和二次处理
- **科室会签版 Word 生成**：含对账表、差异说明、质控办/信息科/科室主任签字栏

## 目录结构

```
quality-caliber-bridge/
├── src/
│   ├── parser/        # CSV 读取与字段标准化
│   ├── engine/        # 口径映射规则引擎
│   ├── output/        # CSV/Word 输出生成
│   └── utils/         # 校验器、日志等
├── tests/             # 单元测试与集成测试
├── sample_data/       # 脱敏样例数据
├── requirements.txt
└── README.md
```

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 准备数据

在 `sample_data/` 下放置四个 CSV 文件（字段要求见下文「数据格式」）。

### 运行对账

```bash
python -m src.cli \
  --his sample_data/his_indicator_sample.csv \
  --qc sample_data/qc_system_sample.csv \
  --cp sample_data/clinical_path_sample.csv \
  --insurance sample_data/insurance_sample.csv \
  --output-dir ./output \
  --rule-yaml default_rules.yaml
```

### 输出文件

| 文件 | 说明 |
|------|------|
| `ledger.csv` | 台账对照表（10 字段） |
| `caliber_report.docx` | 科室会签版 Word（含差异说明和签字栏） |
| `data_quality_report.csv` | 数据质量报告 |

## 数据格式

输入 CSV 须包含以下字段（指标名可配置映射）：

| 字段 | 说明 |
|------|------|
| indicator_name | 指标名称 |
| period | 统计周期 |
| department | 科室 |
| value | 指标值 |

输出 CSV 为 10 字段标准格式（见 `task.json` description）。

## CLI 参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--his` | HIS 系统 CSV 路径 | 必填 |
| `--qc` | 质控系统 CSV 路径 | 必填 |
| `--cp` | 临床路径系统 CSV 路径 | 必填 |
| `--insurance` | 医保系统 CSV 路径 | 必填 |
| `--output-dir` | 输出目录 | ./output |
| `--rule-yaml` | 规则 DSL 配置文件 | default_rules.yaml |
| `--threshold` | 差异阈值（%） | 5.0 |
| `--word-template` | 自定义 Word 模板 | 内置模板 |
| `--verbose` | 开启 DEBUG 日志 | False |

## 规则配置

`default_rules.yaml` 中内置常用指标（HIS 指标名 ↔ 质控指标名 ↔ 临床路径指标名 ↔ 医保指标名）的映射规则，业务人员可直接修改 YAML 文件调整映射逻辑，无需改代码。

## 验收故事

> 信息科小王在等级评审前收到质控办的对账需求，需核对 4 个系统的 30+ 指标。导入 4 个 CSV 后，系统 3 分钟生成对账表，发现 3 个 >5% 差异，自动生成科室会签 Word，质控办和信息科签字后直接进入评审材料归档。全程从 2 人天缩短至 20 分钟。

## 使用示例

```bash
# 完整对账演示
python -m src.cli \
  --his sample_data/his_indicator_sample.csv \
  --qc sample_data/qc_system_sample.csv \
  --cp sample_data/clinical_path_sample.csv \
  --insurance sample_data/insurance_sample.csv \
  --output-dir ./output

# 自定义差异阈值
python -m src.cli ... --threshold 3.0
```

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |