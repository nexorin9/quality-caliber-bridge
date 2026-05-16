"""
CSV Reader 单元测试
"""
import pytest
import sys
from pathlib import Path

# 添加项目根目录到 path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from parser.csv_reader import CsvReader


class TestCsvReader:
    """CsvReader 测试类"""

    def test_read_his(self):
        """测试读取 HIS CSV"""
        reader = CsvReader(
            his_path='sample_data/his_indicator_sample.csv',
            qc_path='sample_data/qc_system_sample.csv',
            cp_path='sample_data/clinical_path_sample.csv',
            insurance_path='sample_data/insurance_sample.csv'
        )
        df = reader.read_his()
        assert len(df) == 10
        assert 'source' in df.columns
        assert df['source'].iloc[0] == 'HIS'

    def test_read_qc(self):
        """测试读取质控系统 CSV"""
        reader = CsvReader(
            his_path='sample_data/his_indicator_sample.csv',
            qc_path='sample_data/qc_system_sample.csv',
            cp_path='sample_data/clinical_path_sample.csv',
            insurance_path='sample_data/insurance_sample.csv'
        )
        df = reader.read_qc()
        assert len(df) == 10
        assert 'source' in df.columns
        assert df['source'].iloc[0] == 'QC'

    def test_read_cp(self):
        """测试读取临床路径 CSV"""
        reader = CsvReader(
            his_path='sample_data/his_indicator_sample.csv',
            qc_path='sample_data/qc_system_sample.csv',
            cp_path='sample_data/clinical_path_sample.csv',
            insurance_path='sample_data/insurance_sample.csv'
        )
        df = reader.read_cp()
        assert len(df) == 10
        assert df['source'].iloc[0] == 'CP'

    def test_read_insurance(self):
        """测试读取医保 CSV"""
        reader = CsvReader(
            his_path='sample_data/his_indicator_sample.csv',
            qc_path='sample_data/qc_system_sample.csv',
            cp_path='sample_data/clinical_path_sample.csv',
            insurance_path='sample_data/insurance_sample.csv'
        )
        df = reader.read_insurance()
        assert len(df) == 10
        assert df['source'].iloc[0] == 'INSURANCE'

    def test_read_all(self):
        """测试读取全部 4 个 CSV"""
        reader = CsvReader(
            his_path='sample_data/his_indicator_sample.csv',
            qc_path='sample_data/qc_system_sample.csv',
            cp_path='sample_data/clinical_path_sample.csv',
            insurance_path='sample_data/insurance_sample.csv'
        )
        data = reader.read_all()
        assert 'his' in data
        assert 'qc' in data
        assert 'cp' in data
        assert 'insurance' in data
        assert len(data['his']) == 10
        assert len(data['qc']) == 10
        assert len(data['cp']) == 10
        assert len(data['insurance']) == 10

    def test_file_not_found(self):
        """测试文件不存在时抛出 FileNotFoundError"""
        reader = CsvReader(
            his_path='sample_data/not_exist.csv',
            qc_path='sample_data/qc_system_sample.csv',
            cp_path='sample_data/clinical_path_sample.csv',
            insurance_path='sample_data/insurance_sample.csv'
        )
        with pytest.raises(FileNotFoundError):
            reader.read_his()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])