"""
Tests for Diff Calculator Module
"""
import pytest
import pandas as pd
from src.engine.diff_calculator import DiffCalculator, DiffResult


class TestDiffCalculator:
    """Diff Calculator 单元测试"""

    @pytest.fixture
    def sample_aligned_df(self):
        """创建样例对齐数据"""
        return pd.DataFrame({
            'indicator_name': ['INFECT_RATE', 'COMP_RATE', 'AVG_STAY'],
            'period': ['2025-Q1', '2025-Q1', '2025-Q1'],
            'department': ['内科', '外科', '内科'],
            'his_value': [2.85, 3.12, 8.50],
            'qc_system_value': [2.90, 3.05, 8.60],
            'cp_system_value': [2.88, 3.10, 8.45],
            'insurance_value': [2.92, 3.08, 8.55]
        })

    @pytest.fixture
    def calculator(self):
        """创建差异计算器（阈值 5%）"""
        return DiffCalculator(threshold=5.0)

    def test_calculate_diff_pct_basic(self, calculator):
        """测试基本差异百分比计算"""
        assert calculator.calculate_diff_pct(2.85, 2.90) == pytest.approx(1.75, rel=0.1)
        assert calculator.calculate_diff_pct(2.85, 3.05) == pytest.approx(7.02, rel=0.1)
        assert calculator.calculate_diff_pct(100, 110) == pytest.approx(10.0, rel=0.1)

    def test_calculate_diff_pct_with_zero(self, calculator):
        """测试包含零值的差异计算"""
        assert calculator.calculate_diff_pct(0, 0) == 0.0
        assert calculator.calculate_diff_pct(0, 10) == 100.0
        assert calculator.calculate_diff_pct(10, 0) == 100.0

    def test_calculate_diff_pct_with_none(self, calculator):
        """测试包含 None 的差异计算"""
        assert calculator.calculate_diff_pct(None, 10) == 0.0
        assert calculator.calculate_diff_pct(10, None) == 0.0
        assert calculator.calculate_diff_pct(None, None) == 0.0

    def test_flag_anomalies(self, calculator, sample_aligned_df):
        """测试异常标记功能"""
        flagged = calculator.flag_anomalies(sample_aligned_df)

        assert 'his_qc_diff' in flagged.columns
        assert 'his_cp_diff' in flagged.columns
        assert 'his_insurance_diff' in flagged.columns
        assert 'max_diff_pct' in flagged.columns
        assert 'is_anomaly' in flagged.columns
        assert 'severity' in flagged.columns

    def test_flag_anomalies_threshold(self, calculator, sample_aligned_df):
        """测试阈值标记"""
        # INFECT_RATE 的差异应该很小 (< 5%)
        # COMP_RATE 的差异可能超过阈值
        flagged = calculator.flag_anomalies(sample_aligned_df)

        # 检查是否有异常被标记
        anomaly_rows = flagged[flagged['is_anomaly']]
        assert isinstance(anomaly_rows, pd.DataFrame)

    def test_calculate_pairwise_diffs(self, calculator, sample_aligned_df):
        """测试成对差异计算"""
        first_row = sample_aligned_df.iloc[0]
        diffs = calculator.calculate_pairwise_diffs(first_row)

        assert isinstance(diffs, dict)
        assert 'qc_system_value' in diffs
        assert 'cp_system_value' in diffs
        assert 'insurance_value' in diffs

    def test_calculate_all_diffs(self, calculator, sample_aligned_df):
        """测试计算所有差异"""
        results = calculator.calculate_all_diffs(sample_aligned_df)

        assert len(results) == 3
        assert all(isinstance(r, DiffResult) for r in results)

        # 验证第一个结果（INFECT_RATE，差异小）
        infect_result = results[0]
        assert infect_result.indicator_name == 'INFECT_RATE'
        assert infect_result.diff_pct < 5.0
        assert infect_result.is_anomaly is False

    def test_get_anomaly_indicators(self, calculator, sample_aligned_df):
        """测试获取异常指标列表"""
        calculator.calculate_all_diffs(sample_aligned_df)
        anomalies = calculator.get_anomaly_indicators()

        assert isinstance(anomalies, list)

    def test_get_high_severity_indicators(self, calculator, sample_aligned_df):
        """测试获取高严重程度指标列表"""
        calculator.calculate_all_diffs(sample_aligned_df)
        high_severity = calculator.get_high_severity_indicators()

        assert isinstance(high_severity, list)

    def test_export_diff_report(self, calculator, sample_aligned_df):
        """测试导出差异报告"""
        calculator.calculate_all_diffs(sample_aligned_df)
        report = calculator.export_diff_report()

        assert isinstance(report, pd.DataFrame)
        assert len(report) == 3
        assert 'indicator_name' in report.columns
        assert 'diff_pct' in report.columns
        assert 'is_anomaly' in report.columns

    def test_get_summary_stats(self, calculator, sample_aligned_df):
        """测试获取统计摘要"""
        calculator.calculate_all_diffs(sample_aligned_df)
        stats = calculator.get_summary_stats()

        assert 'total' in stats
        assert 'anomaly_count' in stats
        assert 'avg_diff_pct' in stats
        assert 'max_diff_pct' in stats
        assert stats['total'] == 3

    def test_custom_threshold(self):
        """测试自定义阈值"""
        calculator = DiffCalculator(threshold=10.0)

        # 差异小于 10% 应该不标记为异常
        test_df = pd.DataFrame({
            'indicator_name': ['TEST'],
            'period': ['2025-Q1'],
            'department': ['内科'],
            'his_value': [10.0],
            'qc_system_value': [10.5],  # 5% 差异
            'cp_system_value': [10.5],
            'insurance_value': [10.5]
        })

        flagged = calculator.flag_anomalies(test_df)
        # pandas may return numpy.bool_ instead of Python False, use == for comparison
        assert flagged['is_anomaly'].iloc[0] == False

    def test_empty_dataframe(self, calculator):
        """测试空 DataFrame"""
        empty_df = pd.DataFrame(columns=[
            'indicator_name', 'period', 'department',
            'his_value', 'qc_system_value', 'cp_system_value', 'insurance_value'
        ])

        results = calculator.calculate_all_diffs(empty_df)
        assert len(results) == 0

        stats = calculator.get_summary_stats()
        assert stats['total'] == 0