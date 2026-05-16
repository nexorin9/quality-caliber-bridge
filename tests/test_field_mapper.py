"""
Unit tests for FieldMapper
"""
import pytest
import pandas as pd
from src.parser.field_mapper import FieldMapper, DEFAULT_INDICATOR_MAPPING, DEFAULT_DEPT_MAPPING


class TestFieldMapper:
    """Test FieldMapper class"""

    def setup_method(self):
        """Set up test fixtures"""
        self.mapper = FieldMapper()

    def test_normalize_indicator_name_exact_match(self):
        """Test exact match normalization"""
        assert self.mapper.normalize_indicator_name('医院感染发生率') == 'INFECT_RATE'
        assert self.mapper.normalize_indicator_name('手术并发症率') == 'COMP_RATE'
        assert self.mapper.normalize_indicator_name('平均住院日') == 'AVG_STAY'

    def test_normalize_indicator_name_fuzzy_match(self):
        """Test fuzzy match normalization"""
        assert self.mapper.normalize_indicator_name('医院感染') == 'INFECT_RATE'
        assert self.mapper.normalize_indicator_name('感染发生率') == 'INFECT_RATE'
        assert self.mapper.normalize_indicator_name('平均住院天数') == 'AVG_STAY'

    def test_normalize_indicator_name_unknown(self):
        """Test unknown indicator returns uppercased original"""
        result = self.mapper.normalize_indicator_name('未知指标XYZ')
        assert result == '未知指标XYZ'

    def test_normalize_indicator_name_non_string(self):
        """Test non-string input returns UNKNOWN"""
        assert self.mapper.normalize_indicator_name(None) == 'UNKNOWN'
        assert self.mapper.normalize_indicator_name(123) == 'UNKNOWN'

    def test_map_department_code_exact(self):
        """Test exact department code mapping"""
        assert self.mapper.map_department_code('内科') == 'INT'
        assert self.mapper.map_department_code('外科') == 'SUR'
        assert self.mapper.map_department_code('儿科') == 'PED'
        assert self.mapper.map_department_code('ICU') == 'ICU'

    def test_map_department_code_fuzzy(self):
        """Test fuzzy department code mapping"""
        assert self.mapper.map_department_code('心内科') == 'CARD'
        assert self.mapper.map_department_code('消化科') == 'GI'

    def test_map_department_code_unknown(self):
        """Test unknown department returns first 4 chars truncated"""
        result = self.mapper.map_department_code('未知科室ABC')
        assert result == '未知科室'

    def test_rename_fields_basic(self):
        """Test basic field renaming"""
        df = pd.DataFrame({
            '指标名称': ['医院感染发生率', '手术并发症率'],
            '医院名称': ['某医院', '某医院'],
            '期间': ['2024-01', '2024-01'],
            '科室': ['内科', '外科'],
            '值': [5.2, 3.1]
        })

        result = self.mapper.rename_fields(df)

        assert 'indicator_name' in result.columns
        assert 'hospital_name' in result.columns
        assert 'period' in result.columns
        assert 'department' in result.columns
        assert 'value' in result.columns

        # Check indicator names are normalized
        assert result['indicator_name'].iloc[0] == 'INFECT_RATE'
        assert result['indicator_name'].iloc[1] == 'COMP_RATE'

        # Check department codes
        assert result['department'].iloc[0] == 'INT'
        assert result['department'].iloc[1] == 'SUR'

    def test_rename_fields_with_aliases(self):
        """Test field renaming with alternative column names"""
        df = pd.DataFrame({
            '指标': ['平均住院日'],
            '医院': ['某医院'],
            '周期': ['2024-01'],
            '科室名称': ['内科'],
            '数值': [5.0]
        })

        result = self.mapper.rename_fields(df)

        assert 'indicator_name' in result.columns
        assert 'hospital_name' in result.columns
        assert 'period' in result.columns
        assert 'department' in result.columns
        assert 'value' in result.columns

    def test_apply_mapping(self):
        """Test applying mapping to multiple data sources"""
        data = {
            'his': pd.DataFrame({
                '指标名称': ['医院感染发生率'],
                '医院名称': ['某医院'],
                '期间': ['2024-01'],
                '科室': ['内科'],
                '值': [5.0]
            }),
            'qc': pd.DataFrame({
                '指标名称': ['医院感染发生率'],
                '医院名称': ['某医院'],
                '期间': ['2024-01'],
                '科室': ['内科'],
                '值': [5.2]
            })
        }

        result = self.mapper.apply_mapping(data)

        assert 'his' in result
        assert 'qc' in result
        assert result['his']['indicator_name'].iloc[0] == 'INFECT_RATE'
        assert result['qc']['indicator_name'].iloc[0] == 'INFECT_RATE'

    def test_custom_mapping(self):
        """Test custom mapping configuration"""
        custom_indicator = {'自定义指标': 'CUSTOM_INDICATOR'}
        custom_dept = {'自定义科室': 'CUST'}

        mapper = FieldMapper(
            indicator_mapping=custom_indicator,
            dept_mapping=custom_dept
        )

        assert mapper.normalize_indicator_name('自定义指标') == 'CUSTOM_INDICATOR'
        assert mapper.map_department_code('自定义科室') == 'CUST'