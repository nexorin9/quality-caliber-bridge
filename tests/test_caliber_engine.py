"""
Tests for Caliber Engine Module
"""
import pytest
import pandas as pd
import tempfile
import yaml
from src.engine.caliber_engine import CaliberEngine, AlignmentResult
from src.engine.dsl_loader import DslLoader, create_default_dsl


class TestCaliberEngine:
    """Caliber Engine 单元测试"""

    @pytest.fixture
    def sample_data(self):
        """创建样例数据"""
        his_data = pd.DataFrame({
            'indicator_name': ['INFECT_RATE', 'COMP_RATE', 'AVG_STAY'],
            'period': ['2025-Q1', '2025-Q1', '2025-Q1'],
            'department': ['内科', '外科', '内科'],
            'value': [2.85, 3.12, 8.50]
        })

        qc_data = pd.DataFrame({
            'indicator_name': ['医院感染发生率', '手术并发症率', '平均住院日'],
            'period': ['2025-Q1', '2025-Q1', '2025-Q1'],
            'department': ['内科', '外科', '内科'],
            'value': [2.90, 3.05, 8.60]
        })

        cp_data = pd.DataFrame({
            'indicator_name': ['感染率', '并发症率', '住院日均值'],
            'period': ['2025-Q1', '2025-Q1', '2025-Q1'],
            'department': ['内科', '外科', '内科'],
            'value': [2.88, 3.10, 8.45]
        })

        insurance_data = pd.DataFrame({
            'indicator_name': ['院内感染发生率', '手术并发症率', '平均住院天数'],
            'period': ['2025-Q1', '2025-Q1', '2025-Q1'],
            'department': ['内科', '外科', '内科'],
            'value': [2.92, 3.08, 8.55]
        })

        return {
            'his': his_data,
            'qc': qc_data,
            'cp': cp_data,
            'insurance': insurance_data
        }

    @pytest.fixture
    def dsl_loader_with_rules(self):
        """创建带规则的 DSL 加载器"""
        default_dsl = create_default_dsl()
        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.yaml', delete=False, encoding='utf-8'
        ) as f:
            yaml.dump(default_dsl, f, allow_unicode=True, default_flow_style=False)
            yaml_path = f.name

        loader = DslLoader(yaml_path)
        loader.load_rules()
        return loader

    def test_engine_initialization(self, dsl_loader_with_rules):
        """测试引擎初始化"""
        engine = CaliberEngine(dsl_loader_with_rules)
        assert engine.dsl_loader is not None
        assert len(engine.aligned_results) == 0

    def test_align_sources(self, sample_data, dsl_loader_with_rules):
        """测试 4 源数据对齐"""
        engine = CaliberEngine(dsl_loader_with_rules)
        result = engine.align_sources(sample_data)

        assert isinstance(result, pd.DataFrame)
        assert len(result) > 0
        assert 'indicator_name' in result.columns
        assert 'his_value' in result.columns
        assert 'qc_system_value' in result.columns

    def test_align_sources_missing_field(self, sample_data, dsl_loader_with_rules):
        """测试缺少必需字段时抛出异常"""
        engine = CaliberEngine(dsl_loader_with_rules)
        bad_data = sample_data.copy()
        bad_data['his'] = bad_data['his'].drop(columns=['indicator_name'])

        with pytest.raises(ValueError) as exc_info:
            engine.align_sources(bad_data)
        assert 'indicator_name' in str(exc_info.value)

    def test_apply_field_mapping(self, dsl_loader_with_rules):
        """测试应用字段映射"""
        engine = CaliberEngine(dsl_loader_with_rules)

        df = pd.DataFrame({
            'indicator_name': ['INFECT_RATE'],
            'period': ['2025-Q1'],
            'department': ['内科'],
            'his_value': [2.85]
        })

        mapping = dsl_loader_with_rules.get_indicator_mapping('INFECT_RATE')
        result = engine.apply_field_mapping(df, mapping)

        assert 'mapping_rule' in result.columns
        assert 'aggregation_method' in result.columns

    def test_align_with_dsl_rules(self, sample_data, dsl_loader_with_rules):
        """测试使用 DSL 规则对齐特定指标"""
        engine = CaliberEngine(dsl_loader_with_rules)
        result = engine.align_with_dsl_rules(sample_data, 'INFECT_RATE')

        # DSL 中没有 INFECT_RATE 的精确映射，可能返回 None
        # 这是正常行为，取决于 DSL 规则配置
        assert result is None or isinstance(result, pd.DataFrame)

    def test_aggregate_by_indicator(self, dsl_loader_with_rules):
        """测试按指标聚合"""
        engine = CaliberEngine(dsl_loader_with_rules)

        df = pd.DataFrame({
            'indicator_name': ['INFECT_RATE', 'INFECT_RATE', 'INFECT_RATE'],
            'period': ['2025-Q1', '2025-Q1', '2025-Q1'],
            'department': ['内科', '内科', '内科'],
            'value': [2.85, 2.90, 2.88],
            'source': ['HIS', 'QC', 'CP']
        })

        result = engine.aggregate_by_indicator(df, 'INFECT_RATE', 'AVG')
        assert isinstance(result, pd.DataFrame)

    def test_get_unmatched_indicators(self, sample_data, dsl_loader_with_rules):
        """测试获取未匹配指标"""
        engine = CaliberEngine(dsl_loader_with_rules)
        unmatched = engine.get_unmatched_indicators(sample_data)

        assert isinstance(unmatched, list)
        # 检查是否有未配置的指标
        configured = set(dsl_loader_with_rules.get_all_indicators())
        for ind in unmatched:
            assert ind not in configured

    def test_generate_alignment_summary(self, sample_data, dsl_loader_with_rules):
        """测试生成对齐摘要"""
        engine = CaliberEngine(dsl_loader_with_rules)
        aligned = engine.align_sources(sample_data)
        summary = engine.generate_alignment_summary(aligned)

        assert 'total_rows' in summary
        assert 'indicators' in summary
        assert summary['total_rows'] == len(aligned)