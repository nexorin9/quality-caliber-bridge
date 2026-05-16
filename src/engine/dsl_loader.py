"""
DSL Loader Module - 口径映射规则 DSL 加载器
支持 YAML 格式的规则配置：指标名映射、聚合方式声明、字段对应关系
"""
import yaml
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field


@dataclass
class IndicatorMapping:
    """单个指标的映射规则"""
    target_name: str  # 目标指标名（标准化后的英文标识符）
    source_fields: Dict[str, str]  # 数据源字段映射 {"HIS": "感染率", "QC": "医院感染发生率", ...}
    aggregation: str = "SUM"  # 聚合方式：SUM/AVG/COUNT/FIRST
    description: str = ""  # 指标描述


@dataclass
class AggregationRule:
    """聚合方式规则"""
    method: str  # SUM | AVG | COUNT | FIRST
    source_date_field: str = "period"  # 日期/期间字段
    group_by: List[str] = field(default_factory=lambda: ["indicator_name", "department"])


@dataclass
class FieldAlias:
    """字段别名映射"""
    source: str  # 数据源（HIS/QC/CP/INSURANCE）
    aliases: Dict[str, str]  # 别名到标准字段名的映射


class DslValidationError(Exception):
    """DSL 验证错误"""
    pass


class DslLoader:
    """口径映射规则 DSL 加载器"""

    SUPPORTED_AGGREGATION_METHODS = {"SUM", "AVG", "COUNT", "FIRST"}

    def __init__(self, yaml_path: Optional[str] = None):
        """
        初始化 DSL 加载器

        Args:
            yaml_path: YAML 规则文件路径，None 时使用默认配置
        """
        self.yaml_path = Path(yaml_path) if yaml_path else None
        self.indicator_mappings: Dict[str, IndicatorMapping] = {}
        self.aggregation_rules: Dict[str, AggregationRule] = {}
        self.field_aliases: Dict[str, FieldAlias] = {}
        self._raw_config: Optional[Dict[str, Any]] = None

    def load_rules(self, yaml_path: Optional[str] = None) -> Dict[str, Any]:
        """
        加载并解析 YAML 规则文件

        Args:
            yaml_path: YAML 文件路径，若为 None 则使用初始化时的路径

        Returns:
            解析后的规则配置字典

        Raises:
            FileNotFoundError: YAML 文件不存在
            DslValidationError: DSL 格式验证失败
        """
        path = Path(yaml_path) if yaml_path else self.yaml_path
        if not path:
            raise DslValidationError("未指定 YAML 文件路径")

        if not path.exists():
            raise FileNotFoundError(f"DSL 规则文件不存在: {path}")

        with open(path, 'r', encoding='utf-8') as f:
            self._raw_config = yaml.safe_load(f)

        self._validate_dsl_structure()
        self._parse_indicator_mappings()
        self._parse_aggregation_rules()
        self._parse_field_aliases()

        return {
            'indicator_mappings': self.indicator_mappings,
            'aggregation_rules': self.aggregation_rules,
            'field_aliases': self.field_aliases
        }

    def _validate_dsl_structure(self) -> None:
        """验证 DSL 基本结构"""
        if not self._raw_config:
            raise DslValidationError("DSL 配置为空")

        required_sections = ['indicator_mappings']
        for section in required_sections:
            if section not in self._raw_config:
                raise DslValidationError(f"DSL 缺少必需章节: {section}")

        # 验证 indicator_mappings 结构
        imappings = self._raw_config.get('indicator_mappings', {})
        if not isinstance(imappings, dict):
            raise DslValidationError("indicator_mappings 须为字典结构")

        for target_name, config in imappings.items():
            if not isinstance(config, dict):
                raise DslValidationError(f"指标 '{target_name}' 的配置须为字典")

            # 检查必需字段
            if 'source_fields' not in config:
                raise DslValidationError(f"指标 '{target_name}' 缺少 source_fields")

            if not isinstance(config['source_fields'], dict):
                raise DslValidationError(f"指标 '{target_name}' 的 source_fields 须为字典")

            # 验证聚合方式
            agg = config.get('aggregation', 'SUM').upper()
            if agg not in self.SUPPORTED_AGGREGATION_METHODS:
                raise DslValidationError(
                    f"指标 '{target_name}' 的聚合方式 '{agg}' 不支持，"
                    f"仅支持: {', '.join(self.SUPPORTED_AGGREGATION_METHODS)}"
                )

    def _parse_indicator_mappings(self) -> None:
        """解析指标映射配置"""
        imappings = self._raw_config.get('indicator_mappings', {})

        for target_name, config in imappings.items():
            self.indicator_mappings[target_name] = IndicatorMapping(
                target_name=target_name,
                source_fields=config['source_fields'],
                aggregation=config.get('aggregation', 'SUM').upper(),
                description=config.get('description', '')
            )

    def _parse_aggregation_rules(self) -> None:
        """解析聚合规则"""
        agg_rules = self._raw_config.get('aggregation_rules', {})

        for method, rule_config in agg_rules.items():
            method_upper = method.upper()
            if method_upper not in self.SUPPORTED_AGGREGATION_METHODS:
                continue

            self.aggregation_rules[method_upper] = AggregationRule(
                method=method_upper,
                source_date_field=rule_config.get('source_date_field', 'period'),
                group_by=rule_config.get('group_by', ['indicator_name', 'department'])
            )

    def _parse_field_aliases(self) -> None:
        """解析字段别名"""
        aliases = self._raw_config.get('field_aliases', {})

        for source, alias_config in aliases.items():
            self.field_aliases[source] = FieldAlias(
                source=source,
                aliases=alias_config.get('aliases', {}) if isinstance(alias_config, dict) else {}
            )

    def get_indicator_mapping(self, indicator_name: str) -> Optional[IndicatorMapping]:
        """获取指定指标的映射规则"""
        return self.indicator_mappings.get(indicator_name)

    def get_all_indicators(self) -> List[str]:
        """获取所有已配置的指标名"""
        return list(self.indicator_mappings.keys())

    def get_aggregation_method(self, indicator_name: str) -> str:
        """获取指定指标的聚合方式"""
        mapping = self.get_indicator_mapping(indicator_name)
        return mapping.aggregation if mapping else "SUM"

    def to_dict(self) -> Dict[str, Any]:
        """导出规则为字典（用于序列化或调试）"""
        return {
            'indicator_mappings': {
                name: {
                    'target_name': m.target_name,
                    'source_fields': m.source_fields,
                    'aggregation': m.aggregation,
                    'description': m.description
                }
                for name, m in self.indicator_mappings.items()
            },
            'aggregation_rules': {
                method: {
                    'method': r.method,
                    'source_date_field': r.source_date_field,
                    'group_by': r.group_by
                }
                for method, r in self.aggregation_rules.items()
            },
            'field_aliases': {
                source: {'aliases': fa.aliases}
                for source, fa in self.field_aliases.items()
            }
        }


def create_default_dsl() -> Dict[str, Any]:
    """
    创建默认 DSL 配置（用于内置规则或测试）

    Returns:
        默认 DSL 配置字典
    """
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
                    'QC': '手术并发症发生率',
                    'CP': '并发症率',
                    'INSURANCE': '手术并发症率'
                },
                'aggregation': 'AVG',
                'description': '手术并发症发生率（%）'
            },
            'AVG_STAY': {
                'source_fields': {
                    'HIS': '平均住院日',
                    'QC': '平均住院天数',
                    'CP': '住院日均值',
                    'INSURANCE': '平均住院天数'
                },
                'aggregation': 'AVG',
                'description': '平均住院天数'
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
                    '感染率': 'INFECT_RATE',
                    '并发症率': 'COMP_RATE'
                }
            }
        }
    }


if __name__ == '__main__':
    # 测试默认 DSL
    loader = DslLoader()
    default_dsl = create_default_dsl()
    print("默认 DSL 配置:")
    print(yaml.dump(default_dsl, allow_unicode=True, default_flow_style=False))