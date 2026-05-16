"""
Data Contract Validator - 10字段完整性校验、值域校验、异常值检测
"""
import pandas as pd
from dataclasses import dataclass, field
from typing import List, Dict, Optional


@dataclass
class ValidationResult:
    """校验结果数据类"""
    passed: bool
    failed: bool
    warnings: bool
    errors: List[str] = field(default_factory=list)
    warnings_list: List[str] = field(default_factory=list)
    summary: Dict[str, int] = field(default_factory=dict)


class DataValidator:
    """数据契约校验器"""

    # 必需的10个字段
    REQUIRED_FIELDS = [
        'indicator_name', 'hospital_name', 'period', 'department',
        'his_value', 'qc_system_value', 'cp_system_value', 'insurance_value',
        'diff_pct', 'caliber_note'
    ]

    # 数值字段（应可转为数值）
    NUMERIC_FIELDS = ['his_value', 'qc_system_value', 'cp_system_value', 'insurance_value', 'diff_pct']

    def __init__(self):
        self.errors = []
        self.warnings_list = []

    def validate_contract(self, df: pd.DataFrame) -> ValidationResult:
        """
        10字段完整性校验
        - 检查必需字段是否存在
        - 检查每行数据是否完整（非空）
        """
        self.errors = []
        self.warnings_list = []

        if df is None or df.empty:
            self.errors.append("数据为空")
            return ValidationResult(
                passed=False, failed=True, warnings=False,
                errors=self.errors, summary={'total_rows': 0, 'valid_rows': 0}
            )

        # 检查必需字段是否存在
        missing_fields = []
        for field_name in self.REQUIRED_FIELDS:
            if field_name not in df.columns:
                missing_fields.append(field_name)

        if missing_fields:
            self.errors.append(f"缺少必需字段: {', '.join(missing_fields)}")
            return ValidationResult(
                passed=False, failed=True, warnings=len(self.warnings_list) > 0,
                errors=self.errors, warnings_list=self.warnings_list,
                summary={'total_rows': len(df), 'valid_rows': 0}
            )

        # 检查空值行
        empty_rows = df[self.REQUIRED_FIELDS].isnull().any(axis=1)
        empty_count = empty_rows.sum()
        if empty_count > 0:
            self.warnings_list.append(f"发现 {empty_count} 行存在空值")

        # 检查空字符串
        for field_name in self.REQUIRED_FIELDS:
            if field_name in df.columns:
                empty_string_count = (df[field_name].astype(str).str.strip() == '').sum()
                if empty_string_count > 0:
                    self.warnings_list.append(f"字段 {field_name} 有 {empty_string_count} 个空字符串值")

        passed = len(self.errors) == 0
        return ValidationResult(
            passed=passed,
            failed=len(self.errors) > 0,
            warnings=len(self.warnings_list) > 0,
            errors=self.errors,
            warnings_list=self.warnings_list,
            summary={
                'total_rows': len(df),
                'valid_rows': len(df) - empty_count,
                'empty_rows': empty_count
            }
        )

    def validate_value_ranges(self, df: pd.DataFrame) -> ValidationResult:
        """
        数值合理性校验
        - 百分比字段应在合理范围（0-100或0-1）
        - diff_pct 应在合理范围（-100到100）
        - 数值字段不应为负数（根据业务）
        """
        self.errors = []
        self.warnings_list = []

        if df is None or df.empty:
            return ValidationResult(passed=True, failed=False, warnings=False)

        # 检查 diff_pct 范围
        if 'diff_pct' in df.columns:
            diff_out_of_range = df[(df['diff_pct'].notna()) &
                                   ((df['diff_pct'] < -100) | (df['diff_pct'] > 100))]
            if len(diff_out_of_range) > 0:
                self.errors.append(f"diff_pct 超出合理范围(-100%~100%): {len(diff_out_of_range)} 行")
                self.errors.append(f"  范围外值: min={df['diff_pct'].min()}, max={df['diff_pct'].max()}")

        # 检查数值字段是否为负数
        for field_name in self.NUMERIC_FIELDS:
            if field_name in df.columns:
                negative_count = pd.to_numeric(df[field_name], errors='coerce').lt(0).sum()
                if negative_count > 0 and field_name != 'diff_pct':  # diff_pct 可以是负的
                    self.warnings_list.append(f"字段 {field_name} 有 {negative_count} 个负数值")

        # 检查异常大值
        for field_name in self.NUMERIC_FIELDS:
            if field_name in df.columns:
                numeric_values = pd.to_numeric(df[field_name], errors='coerce')
                if numeric_values.notna().any():
                    # 使用 IQR 方法检测异常值
                    Q1 = numeric_values.quantile(0.25)
                    Q3 = numeric_values.quantile(0.75)
                    IQR = Q3 - Q1
                    upper_bound = Q3 + 3 * IQR  # 3倍IQR为异常阈值
                    outliers = numeric_values[numeric_values > upper_bound]
                    if len(outliers) > 0:
                        self.warnings_list.append(
                            f"字段 {field_name} 有 {len(outliers)} 个异常大值 (>{upper_bound:.2f})"
                        )

        passed = len(self.errors) == 0
        return ValidationResult(
            passed=passed,
            failed=len(self.errors) > 0,
            warnings=len(self.warnings_list) > 0,
            errors=self.errors,
            warnings_list=self.warnings_list,
            summary={
                'fields_checked': len(self.NUMERIC_FIELDS)
            }
        )

    def generate_validation_report(self, df: pd.DataFrame) -> ValidationResult:
        """
        生成校验报告 - 综合所有校验项
        """
        contract_result = self.validate_contract(df)
        range_result = self.validate_value_ranges(df)

        # 合并错误和警告
        all_errors = contract_result.errors + range_result.errors
        all_warnings = contract_result.warnings_list + range_result.warnings_list

        passed = len(all_errors) == 0
        failed = len(all_errors) > 0
        warnings = len(all_warnings) > 0

        summary = {
            'total_rows': len(df) if df is not None and not df.empty else 0,
            'contract_passed': contract_result.passed,
            'range_passed': range_result.passed,
        }
        summary.update(contract_result.summary)
        summary.update(range_result.summary)

        return ValidationResult(
            passed=passed,
            failed=failed,
            warnings=warnings,
            errors=all_errors,
            warnings_list=all_warnings,
            summary=summary
        )