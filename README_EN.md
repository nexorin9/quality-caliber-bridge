# Quality Caliber Bridge

Quality Indicator Calibration Reconciliation Tool — Multi-system Indicator Consistency Validation and Department Sign-off Document Generation for Hospitals.

## Product Positioning

Helps the IT department data team and quality control office quickly complete indicator calibration reconciliation across four data sources: HIS, Quality Control System, Clinical Pathways, and Medical Insurance. Generates department sign-off Word documents, reducing what originally took 2 person-days of manual reconciliation to 20 minutes.

## Core Features

- **Four-source CSV reading**: Independent parsing and field standardization for HIS, Quality Control System, Clinical Pathways, and Medical Insurance data sources
- **Calibration mapping rule engine**: YAML DSL-based configurable rules, supporting many-to-many field mapping and aggregation conflict detection
- **Difference percentage calculation**: Automatic calculation of differences between sources, flagged in red above threshold (default 5%)
- **Ledger comparison table CSV output**: 10-field standard format for easy archiving and secondary processing
- **Department sign-off Word generation**: Includes reconciliation table, difference explanations, and signature fields for Quality Control Office / IT Department / Department Director

## Directory Structure

```
quality-caliber-bridge/
├── src/
│   ├── parser/        # CSV reading and field standardization
│   ├── engine/        # Calibration mapping rule engine
│   ├── output/        # CSV/Word output generation
│   └── utils/         # Validators, logging, etc.
├── tests/             # Unit tests and integration tests
├── sample_data/       # Desensitized sample data
├── requirements.txt
└── README.md
```

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Prepare Data

Place four CSV files under `sample_data/` (field requirements see "Data Format" below).

### Run Reconciliation

```bash
python -m src.cli \
  --his sample_data/his_indicator_sample.csv \
  --qc sample_data/qc_system_sample.csv \
  --cp sample_data/clinical_path_sample.csv \
  --insurance sample_data/insurance_sample.csv \
  --output-dir ./output \
  --rule-yaml default_rules.yaml
```

### Output Files

| File | Description |
|------|-------------|
| `ledger.csv` | Ledger comparison table (10 fields) |
| `caliber_report.docx` | Department sign-off Word (includes difference explanations and signature fields) |
| `data_quality_report.csv` | Data quality report |

## Data Format

Input CSVs must contain the following fields (indicator names can be configured for mapping):

| Field | Description |
|-------|-------------|
| indicator_name | Indicator name |
| period | Reporting period |
| department | Department |
| value | Indicator value |

Output CSV is in 10-field standard format (see `task.json` description).

## CLI Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--his` | HIS system CSV path | Required |
| `--qc` | Quality control system CSV path | Required |
| `--cp` | Clinical pathways system CSV path | Required |
| `--insurance` | Medical insurance system CSV path | Required |
| `--output-dir` | Output directory | ./output |
| `--rule-yaml` | Rule DSL config file | default_rules.yaml |
| `--threshold` | Difference threshold (%) | 5.0 |
| `--word-template` | Custom Word template | Built-in template |
| `--verbose` | Enable DEBUG logging | False |

## Rule Configuration

`default_rules.yaml` includes built-in mapping rules for common indicators (HIS indicator name ↔ Quality Control indicator name ↔ Clinical Pathways indicator name ↔ Medical Insurance indicator name). Business staff can directly modify the YAML file to adjust mapping logic without changing code.

## Acceptance Story

> IT staff member Xiao Wang receives a reconciliation request from the Quality Control Office before a hospital accreditation review, needing to verify 30+ indicators across 4 systems. After importing 4 CSV files, the system generates a reconciliation table in 3 minutes, identifying 3 differences exceeding 5%, and automatically generates a department sign-off Word document. After signatures from Quality Control and IT departments, it goes directly into accreditation review materials for archiving. The entire process is reduced from 2 person-days to 20 minutes.

## Usage Examples

```bash
# Full reconciliation demo
python -m src.cli \
  --his sample_data/his_indicator_sample.csv \
  --qc sample_data/qc_system_sample.csv \
  --cp sample_data/clinical_path_sample.csv \
  --insurance sample_data/insurance_sample.csv \
  --output-dir ./output

# Custom difference threshold
python -m src.cli ... --threshold 3.0
```

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
