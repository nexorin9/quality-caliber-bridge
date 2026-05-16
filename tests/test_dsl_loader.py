"""
Tests for DSL Loader Module
"""
import pytest
import tempfile
import yaml
from pathlib import Path
from src.engine.dsl_loader import (
    DslLoader, DslValidationError, IndicatorMapping,
    create_default_dsl
)


class TestDslLoader:
    """DSL Loader 单元测试"""

    @pytest.fixture
    def valid_yaml_content(self):
        """有效 YAML 配置"""
        return {
            'indicator_mappings': {
                'INFECT_RATE': {
                    'source_fields': {
                        'HIS': '医院感染发生率',
                        'QC': '医院感染发生率',
                        'CP': '感染率',
                        'INSURANCE': '院内感染发生率'
                    },
                    'aggregation': 'AVG',
                    'description': '医院感染发生率（%）'
                },
                'COMP_RATE': {
                    'source_fields': {
                        'HIS': '手术并发症率',
                        'QC': '手术并发症发生率'
                    },
                    'aggregation': 'SUM',
                    'description': '手术并发症率'
                }
            },
            'aggregation_rules': {
                'AVG': {
                    'source_date_field': 'period',
                    'group_by': ['indicator_name', 'department']
                }
            },
            'field_aliases': {
                'HIS': {
                    'aliases': {
                        '感染率': 'INFECT_RATE'
                    }
                }
            }
        }

    @pytest.fixture
    def yaml_file(self, valid_yaml_content):
        """创建临时 YAML 文件"""
        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.yaml', delete=False, encoding='utf-8'
        ) as f:
            yaml.dump(valid_yaml_content, f, allow_unicode=True, default_flow_style=False)
            return f.name

    def test_load_rules_success(self, yaml_file):
        """测试成功加载规则"""
        loader = DslLoader(yaml_file)
        result = loader.load_rules()

        assert 'indicator_mappings' in result
        assert 'aggregation_rules' in result
        assert 'field_aliases' in result

        # 验证指标映射
        assert 'INFECT_RATE' in loader.indicator_mappings
        assert 'COMP_RATE' in loader.indicator_mappings

        # 验证聚合方式
        assert loader.get_aggregation_method('INFECT_RATE') == 'AVG'
        assert loader.get_aggregation_method('COMP_RATE') == 'SUM'

    def test_load_rules_file_not_found(self):
        """测试文件不存在时抛出异常"""
        loader = DslLoader()
        with pytest.raises(FileNotFoundError):
            loader.load_rules('/nonexistent/path/rules.yaml')

    def test_validate_dsl_missing_section(self):
        """测试 DSL 缺少必需章节"""
        invalid_yaml = {
            'aggregation_rules': {}
            # 缺少 indicator_mappings
        }

        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.yaml', delete=False, encoding='utf-8'
        ) as f:
            yaml.dump(invalid_yaml, f, allow_unicode=True, default_flow_style=False)
            yaml_path = f.name

        loader = DslLoader(yaml_path)
        with pytest.raises(DslValidationError) as exc_info:
            loader.load_rules()

        assert 'indicator_mappings' in str(exc_info.value)

    def test_validate_dsl_invalid_aggregation(self):
        """测试无效聚合方式"""
        invalid_yaml = {
            'indicator_mappings': {
                'TEST_INDICATOR': {
                    'source_fields': {'HIS': 'test'},
                    'aggregation': 'INVALID_METHOD'
                }
            }
        }

        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.yaml', delete=False, encoding='utf-8'
        ) as f:
            yaml.dump(invalid_yaml, f, allow_unicode=True, default_flow_style=False)
            yaml_path = f.name

        loader = DslLoader(yaml_path)
        with pytest.raises(DslValidationError) as exc_info:
            loader.load_rules()

        assert 'INVALID_METHOD' in str(exc_info.value)

    def test_get_indicator_mapping(self, yaml_file):
        """测试获取指定指标的映射规则"""
        loader = DslLoader(yaml_file)
        loader.load_rules()

        mapping = loader.get_indicator_mapping('INFECT_RATE')
        assert mapping is not None
        assert mapping.target_name == 'INFECT_RATE'
        assert mapping.aggregation == 'AVG'
        assert 'HIS' in mapping.source_fields

    def test_get_all_indicators(self, yaml_file):
        """测试获取所有已配置的指标名"""
        loader = DslLoader(yaml_file)
        loader.load_rules()

        indicators = loader.get_all_indicators()
        assert 'INFECT_RATE' in indicators
        assert 'COMP_RATE' in indicators

    def test_create_default_dsl(self):
        """测试创建默认 DSL 配置"""
        default = create_default_dsl()

        assert 'indicator_mappings' in default
        assert 'INFECT_RATE' in default['indicator_mappings']
        assert 'AVG_STAY' in default['indicator_mappings']

        # 验证默认 DSL 可被 loader 解析
        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.yaml', delete=False, encoding='utf-8'
        ) as f:
            yaml.dump(default, f, allow_unicode=True, default_flow_style=False)
            yaml_path = f.name

        loader = DslLoader(yaml_path)
        result = loader.load_rules()

        assert len(loader.indicator_mappings) >= 3

    def test_to_dict_export(self, yaml_file):
        """测试导出规则为字典"""
        loader = DslLoader(yaml_file)
        loader.load_rules()

        exported = loader.to_dict()

        assert 'indicator_mappings' in exported
        assert 'aggregation_rules' in exported
        assert 'field_aliases' in exported

        # 验证可以序列化
        import json
        json_str = json.dumps(exported, ensure_ascii=False)
        assert 'INFECT_RATE' in json_str