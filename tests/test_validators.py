"""
单元测试 - DataValidator
"""
import pytest
import pandas as pd
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from utils.validators import DataValidator, ValidationResult


class TestDataValidator:
    """测试 DataValidator 类"""

    def setup_method(self):
        """每个测试前创建 fresh validator"""
        self.validator = DataValidator()

    def get_sample_df(self):
        """创建标准测试数据"""
        return pd.DataFrame({
            'indicator_name': ['INFECT_RATE', 'COMP_RATE', 'AVG_STAY'],
            'hospital_name': ['测试医院', '测试医院', '测试医院'],
            'period': ['2024-01', '2024-01', '2024-01'],
            'department': ['内科', '外科', '内科'],
            'his_value': [5.2, 3.1, 8.5],
            'qc_system_value': [5.5, 3.0, 8.0],
            'cp_system_value': [5.3, 3.2, 8.3],
            'insurance_value': [5.4, 3.1, 8.4],
            'diff_pct': [0.3, -0.1, -0.2],
            'caliber_note': ['', '', '']
        })

    def test_validate_contract_pass(self):
        """测试 10 字段完整性校验 - 通过场景"""
        df = self.get_sample_df()
        result = self.validator.validate_contract(df)

        assert result.passed is True
        assert result.failed is False
        assert len(result.errors) == 0

    def test_validate_contract_missing_field(self):
        """测试缺少必需字段"""
        df = self.get_sample_df()
        df = df.drop('his_value', axis=1)  # 缺少 his_value

        result = self.validator.validate_contract(df)

        assert result.passed is False
        assert result.failed is True
        assert any('his_value' in err for err in result.errors)

    def test_validate_contract_empty_dataframe(self):
        """测试空 DataFrame"""
        df = pd.DataFrame()
        result = self.validator.validate_contract(df)

        assert result.passed is False
        assert result.failed is True

    def test_validate_contract_null_rows(self):
        """测试包含空值的行"""
        df = self.get_sample_df()
        df.loc[1, 'his_value'] = None  # 插入空值

        result = self.validator.validate_contract(df)

        assert result.passed is True  # 仍通过（仅警告）
        assert result.warnings is True
        assert any('空值' in w for w in result.warnings_list)

    def test_validate_value_ranges_valid(self):
        """测试数值范围校验 - 正常值"""
        df = self.get_sample_df()
        result = self.validator.validate_value_ranges(df)

        assert result.passed is True
        assert result.failed is False

    def test_validate_value_ranges_diff_pct_out_of_range(self):
        """测试 diff_pct 超出范围"""
        df = self.get_sample_df()
        df.loc[0, 'diff_pct'] = 150.0  # 超出 -100 到 100 范围

        result = self.validator.validate_value_ranges(df)

        assert result.failed is True
        assert any('超出合理范围' in err for err in result.errors)

    def test_validate_value_ranges_outliers(self):
        """测试异常大值检测"""
        # 创建更多数据点使 IQR 异常检测生效（至少需要4个点才能计算quartiles）
        df = pd.DataFrame({
            'indicator_name': ['IND_1', 'IND_2', 'IND_3', 'IND_4', 'IND_5'],
            'hospital_name': ['测试医院'] * 5,
            'period': ['2024-01'] * 5,
            'department': ['内科'] * 5,
            'his_value': [5.0, 5.1, 5.2, 5.3, 1000.0],  # 最后一个是异常大值
            'qc_system_value': [5.0, 5.1, 5.2, 5.3, 5.4],
            'cp_system_value': [5.0, 5.1, 5.2, 5.3, 5.4],
            'insurance_value': [5.0, 5.1, 5.2, 5.3, 5.4],
            'diff_pct': [0.0, 0.0, 0.0, 0.0, 0.0],
            'caliber_note': ['', '', '', '', '']
        })

        result = self.validator.validate_value_ranges(df)

        # 应该产生警告（异常值）
        assert result.warnings is True

    def test_generate_validation_report(self):
        """测试综合校验报告生成"""
        df = self.get_sample_df()
        result = self.validator.generate_validation_report(df)

        assert isinstance(result, ValidationResult)
        assert 'total_rows' in result.summary
        assert result.summary['total_rows'] == 3
        assert result.passed is True

    def test_validation_result_dataclass(self):
        """测试 ValidationResult 数据类"""
        result = ValidationResult(
            passed=True,
            failed=False,
            warnings=False,
            errors=[],
            warnings_list=[],
            summary={'test': 1}
        )

        assert result.passed is True
        assert result.summary['test'] == 1