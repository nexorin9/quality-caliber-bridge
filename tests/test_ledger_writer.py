"""
Tests for LedgerWriter Module - 台账对照表 CSV 输出
"""
import pytest
import pandas as pd
from pathlib import Path
import os
import sys

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from output.ledger_writer import LedgerWriter


class TestLedgerWriter:
    """测试台账写入器"""

    @pytest.fixture
    def ledger_writer(self, tmp_path):
        """创建临时台账写入器"""
        return LedgerWriter(output_dir=str(tmp_path))

    @pytest.fixture
    def sample_aligned_data(self):
        """创建样例对齐数据"""
        return pd.DataFrame({
            'indicator_name': ['INFECT_RATE', 'COMP_RATE', 'AVG_STAY'],
            'period': ['2025-Q1', '2025-Q1', '2025-Q1'],
            'department': ['内科', '外科', '内科'],
            'his_value': [2.85, 3.12, 8.50],
            'qc_system_value': [2.90, 3.05, 8.60],
            'cp_system_value': [2.88, 3.10, 8.45],
            'insurance_value': [2.92, 3.08, 8.55],
            'diff_pct': [1.75, 2.24, 1.18],
            'caliber_note': ['', '', '']
        })

    def test_ledger_writer_init(self, tmp_path):
        """测试 LedgerWriter 初始化"""
        writer = LedgerWriter(output_dir=str(tmp_path))
        assert writer.output_dir == Path(tmp_path)
        assert tmp_path.exists()

    def test_write_ledger(self, ledger_writer, sample_aligned_data):
        """测试写入台账对照表"""
        output_path = ledger_writer.write_ledger(
            sample_aligned_data,
            hospital_name='测试医院'
        )
        assert Path(output_path).exists()

        # 验证内容
        df = pd.read_csv(output_path)
        assert len(df) == 3
        assert 'hospital_name' in df.columns
        assert df['hospital_name'].iloc[0] == '测试医院'

    def test_write_ledger_columns(self, ledger_writer, sample_aligned_data):
        """测试写入的 CSV 包含所有必需字段"""
        output_path = ledger_writer.write_ledger(sample_aligned_data)
        df = pd.read_csv(output_path)

        expected_columns = [
            'indicator_name', 'hospital_name', 'period', 'department',
            'his_value', 'qc_system_value', 'cp_system_value',
            'insurance_value', 'diff_pct', 'caliber_note'
        ]
        for col in expected_columns:
            assert col in df.columns, f"Missing column: {col}"

    def test_mark_diff_rows_below_threshold(self, ledger_writer, sample_aligned_data):
        """测试差异低于阈值时不标记"""
        df = ledger_writer.mark_diff_rows(sample_aligned_data, threshold=5.0)
        assert 'diff_flag' in df.columns
        assert all(df['diff_flag'] == '✓ 正常')

    def test_mark_diff_rows_above_threshold(self, ledger_writer):
        """测试差异超过阈值时标记"""
        data = pd.DataFrame({
            'indicator_name': ['TEST'],
            'period': ['2025-Q1'],
            'department': ['内科'],
            'his_value': [10.0],
            'qc_system_value': [5.0],
            'cp_system_value': [6.0],
            'insurance_value': [7.0],
            'diff_pct': [50.0],  # 超过 5% 阈值
            'caliber_note': ['']
        })
        df = ledger_writer.mark_diff_rows(data, threshold=5.0)
        assert '🔴 超过阈值' in df['diff_flag'].values

    def test_mark_diff_rows_with_nan(self, ledger_writer):
        """测试 NaN 值处理"""
        data = pd.DataFrame({
            'indicator_name': ['TEST'],
            'period': ['2025-Q1'],
            'department': ['内科'],
            'his_value': [10.0],
            'qc_system_value': [5.0],
            'cp_system_value': [None],
            'insurance_value': [7.0],
            'diff_pct': [None],  # NaN
            'caliber_note': ['']
        })
        df = ledger_writer.mark_diff_rows(data, threshold=5.0)
        # NaN 不应该被标记为超过阈值
        assert df['diff_flag'].iloc[0] == '✓ 正常'

    def test_append_to_ledger_new_file(self, ledger_writer, sample_aligned_data):
        """测试追加到新文件"""
        output_path = ledger_writer.append_to_ledger(sample_aligned_data)
        df = pd.read_csv(output_path)
        assert len(df) == 3

    def test_append_to_ledger_existing_file(self, ledger_writer, sample_aligned_data):
        """测试追加到已存在文件"""
        # 第一次写入
        ledger_writer.append_to_ledger(sample_aligned_data)
        # 追加数据
        more_data = sample_aligned_data.copy()
        ledger_writer.append_to_ledger(more_data)
        # 验证数据倍增
        df = pd.read_csv(ledger_writer.output_dir / 'ledger.csv')
        assert len(df) == 6

    def test_generate_summary_csv(self, ledger_writer):
        """测试生成差异摘要 CSV"""
        diff_results = [
            {'indicator': 'INFECT_RATE', 'diff_pct': 2.5, 'status': 'normal'},
            {'indicator': 'COMP_RATE', 'diff_pct': 6.5, 'status': 'anomaly'}
        ]
        output_path = ledger_writer.generate_summary_csv(diff_results)
        assert Path(output_path).exists()

        df = pd.read_csv(output_path)
        assert len(df) == 2
        assert 'generated_at' in df.columns

    def test_export_with_metadata(self, ledger_writer, sample_aligned_data):
        """测试导出台账包含元数据"""
        metadata = {
            'source': 'test',
            'version': '1.0'
        }
        output_path = ledger_writer.export_with_metadata(
            sample_aligned_data,
            metadata=metadata
        )
        df = pd.read_csv(output_path)
        assert 'meta_source' in df.columns
        assert 'meta_version' in df.columns
        assert 'exported_at' in df.columns

    def test_write_ledger_missing_columns_fills_none(self, ledger_writer):
        """测试缺少列时填充 None"""
        data = pd.DataFrame({
            'indicator_name': ['TEST'],
            'his_value': [1.0]
        })
        output_path = ledger_writer.write_ledger(data)
        df = pd.read_csv(output_path)
        assert len(df) == 1
        assert df['indicator_name'].iloc[0] == 'TEST'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])