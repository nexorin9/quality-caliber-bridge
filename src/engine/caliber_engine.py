"""
Caliber Engine Module - 核心口径映射引擎
根据规则 DSL，将 4 源数据按统一口径对齐，处理多对多字段映射
"""
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass

from src.engine.dsl_loader import DslLoader, IndicatorMapping


@dataclass
class AlignmentResult:
    """对齐结果"""
    aligned_data: pd.DataFrame
    unmatched_indicators: List[str]
    mapping_summary: Dict[str, int]


class CaliberEngine:
    """口径映射核心引擎"""

    def __init__(self, dsl_loader: DslLoader):
        """
        初始化口径引擎

        Args:
            dsl_loader: DSL 加载器实例（已加载规则）
        """
        self.dsl_loader = dsl_loader
        self.aligned_results: Dict[str, pd.DataFrame] = {}

    def align_sources(
        self,
        data: Dict[str, pd.DataFrame],
        reference_source: str = "HIS"
    ) -> pd.DataFrame:
        """
        按 indicator_name + period + department 对齐 4 源数据

        Args:
            data: 包含 'his', 'qc', 'cp', 'insurance' 的字典
            reference_source: 参考数据源（默认 HIS）

        Returns:
            对齐后的 DataFrame，包含所有 4 个源的值
        """
        # 确保必需字段存在
        required_cols = ['indicator_name', 'period', 'department']
        for source, df in data.items():
            for col in required_cols:
                if col not in df.columns:
                    raise ValueError(f"数据源 {source} 缺少必需字段: {col}")

        # 以 HIS 为基准构建对齐表
        reference_df = data.get(reference_source, data['his']).copy()

        # 创建结果 DataFrame
        result_rows = []

        for _, ref_row in reference_df.iterrows():
            indicator = ref_row.get('indicator_name')
            period = ref_row.get('period')
            department = ref_row.get('department')

            aligned_row = {
                'indicator_name': indicator,
                'period': period,
                'department': department,
                'his_value': ref_row.get('value'),
                'qc_system_value': None,
                'cp_system_value': None,
                'insurance_value': None,
            }

            # 从其他数据源查找匹配
            for source_name, source_df in data.items():
                if source_name == reference_source:
                    continue

                # 在同源数据中查找匹配
                match = source_df[
                    (source_df['indicator_name'] == indicator) &
                    (source_df['period'] == period) &
                    (source_df['department'] == department)
                ]

                if not match.empty:
                    val = match.iloc[0].get('value')
                    if source_name == 'qc':
                        aligned_row['qc_system_value'] = val
                    elif source_name == 'cp':
                        aligned_row['cp_system_value'] = val
                    elif source_name == 'insurance':
                        aligned_row['insurance_value'] = val

            result_rows.append(aligned_row)

        result_df = pd.DataFrame(result_rows)
        self.aligned_results['aligned'] = result_df
        return result_df

    def apply_field_mapping(
        self,
        df: pd.DataFrame,
        indicator_mapping: Optional[IndicatorMapping] = None
    ) -> pd.DataFrame:
        """
        应用 DSL 规则中的字段映射

        Args:
            df: 对齐后的 DataFrame
            indicator_mapping: 可选的特定指标映射规则

        Returns:
            应用映射后的 DataFrame
        """
        df = df.copy()

        if indicator_mapping:
            # 对特定指标应用映射
            target_name = indicator_mapping.target_name
            source_fields = indicator_mapping.source_fields

            # 标记该行使用的映射来源
            df['mapping_rule'] = target_name
            df['aggregation_method'] = indicator_mapping.aggregation

        return df

    def align_with_dsl_rules(
        self,
        data: Dict[str, pd.DataFrame],
        indicator_name: str
    ) -> Optional[pd.DataFrame]:
        """
        使用 DSL 规则对特定指标进行对齐

        Args:
            data: 4 源数据字典
            indicator_name: 要对齐的指标名

        Returns:
            对齐后的 DataFrame，如果没有找到映射规则则返回 None
        """
        mapping = self.dsl_loader.get_indicator_mapping(indicator_name)
        if not mapping:
            return None

        result_rows = []

        # 获取该指标的源字段映射
        source_fields = mapping.source_fields

        for source_name, source_field in source_fields.items():
            source_df = data.get(source_name.lower())
            if source_df is None:
                # 尝试全名匹配
                for key in data.keys():
                    if key.upper() == source_name.upper():
                        source_df = data[key]
                        break

            if source_df is None:
                continue

            # 查找该源中匹配 indicator_name 的数据
            matched = source_df[
                source_df.get('indicator_name', '') == indicator_name
            ]

            for _, row in matched.iterrows():
                result_rows.append({
                    'indicator_name': indicator_name,
                    'period': row.get('period'),
                    'department': row.get('department'),
                    'source': source_name,
                    'value': row.get('value'),
                    'aggregation': mapping.aggregation,
                    'mapping_rule': mapping.target_name
                })

        if not result_rows:
            return None

        return pd.DataFrame(result_rows)

    def aggregate_by_indicator(
        self,
        df: pd.DataFrame,
        indicator_name: str,
        aggregation_method: str = "AVG"
    ) -> pd.DataFrame:
        """
        按指标聚合数据

        Args:
            df: 包含多源数据的 DataFrame
            indicator_name: 指标名
            aggregation_method: 聚合方法 SUM/AVG/COUNT/FIRST

        Returns:
            聚合后的 DataFrame
        """
        indicator_df = df[df['indicator_name'] == indicator_name].copy()

        if indicator_df.empty:
            return pd.DataFrame()

        group_cols = ['indicator_name', 'period', 'department']
        available_cols = [c for c in group_cols if c in indicator_df.columns]

        if not available_cols:
            return pd.DataFrame()

        # 去除不需要的 source 列进行聚合
        value_cols = ['value']
        agg_dict = {col: aggregation_method.lower() for col in value_cols}

        try:
            aggregated = indicator_df.groupby(available_cols, as_index=False).agg(agg_dict)
            return aggregated
        except Exception:
            # 如果聚合失败，返回原始数据
            return indicator_df

    def get_unmatched_indicators(
        self,
        data: Dict[str, pd.DataFrame]
    ) -> List[str]:
        """
        获取所有数据源中未匹配的指标列表

        Args:
            data: 4 源数据字典

        Returns:
            未匹配指标名列表
        """
        all_indicators = set()

        for source_df in data.values():
            if 'indicator_name' in source_df.columns:
                all_indicators.update(source_df['indicator_name'].unique())

        configured_indicators = set(self.dsl_loader.get_all_indicators())
        unmatched = list(all_indicators - configured_indicators)

        return unmatched

    def generate_alignment_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        生成对齐结果摘要

        Args:
            df: 对齐后的 DataFrame

        Returns:
            摘要字典
        """
        summary = {
            'total_rows': len(df),
            'indicators': df['indicator_name'].nunique() if 'indicator_name' in df.columns else 0,
            'periods': df['period'].nunique() if 'period' in df.columns else 0,
            'departments': df['department'].nunique() if 'department' in df.columns else 0,
        }

        # 统计各源非空值数量
        for col in ['his_value', 'qc_system_value', 'cp_system_value', 'insurance_value']:
            if col in df.columns:
                summary[f'{col}_count'] = df[col].notna().sum()

        return summary

    def export_aligned_data(self, output_path: str) -> None:
        """
        导出对齐结果到 CSV

        Args:
            output_path: 输出文件路径
        """
        if 'aligned' not in self.aligned_results:
            raise ValueError("没有可导出的对齐结果，请先调用 align_sources()")

        self.aligned_results['aligned'].to_csv(output_path, index=False, encoding='utf-8')


if __name__ == '__main__':
    # 测试代码
    from src.engine.dsl_loader import create_default_dsl
    import tempfile
    import yaml

    # 创建临时 DSL 文件
    default_dsl = create_default_dsl()
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
        yaml.dump(default_dsl, f, allow_unicode=True, default_flow_style=False)
        temp_path = f.name

    # 测试引擎
    loader = DslLoader(temp_path)
    loader.load_rules()

    engine = CaliberEngine(loader)
    print(f"已加载 {len(engine.dsl_loader.get_all_indicators())} 个指标映射规则")
    print(f"引擎就绪")