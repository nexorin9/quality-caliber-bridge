"""
Aggregator Conflict Handler Module - 聚合方式冲突处理器
检测 4 源聚合方式差异，生成 caliber_note 说明差异原因
"""
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

from src.engine.dsl_loader import DslLoader


@dataclass
class ConflictInfo:
    """冲突信息"""
    indicator_name: str
    source_pairs: List[Tuple[str, str]]  # 存在冲突的源对
    conflict_reasons: List[str]  # 冲突原因说明
    severity: str  # HIGH / MEDIUM / LOW


class AggregatorConflictHandler:
    """聚合方式冲突处理器"""

    # 常见聚合方式差异对应的业务解释（符合中式实务表述）
    AGGREGATION_CONFLICT_EXPLANATIONS = {
        # 入院 vs 出院日期聚合
        ('admission', 'discharge'): "HIS按出院日期统计，质控系统按入院日期统计",
        ('discharge', 'admission'): "HIS按出院日期统计，质控系统按入院日期统计",
        # 按月 vs 按季度
        ('monthly', 'quarterly'): "HIS按自然月汇总，医保按季度汇总",
        ('quarterly', 'monthly'): "HIS按自然月汇总，医保按季度汇总",
        # 期初 vs 期末
        ('beginning', 'end'): "HIS按期初时间点统计，质控系统按期末时间点统计",
        ('end', 'beginning'): "HIS按期初时间点统计，质控系统按期末时间点统计",
        # 求和 vs 求平均
        ('sum', 'avg'): "HIS使用求和汇总，质控系统使用平均值汇总",
        ('avg', 'sum'): "HIS使用求和汇总，质控系统使用平均值汇总",
    }

    def __init__(self, dsl_loader: Optional[DslLoader] = None):
        """
        初始化冲突处理器

        Args:
            dsl_loader: DSL 加载器（用于获取指标聚合规则）
        """
        self.dsl_loader = dsl_loader
        self.conflicts: List[ConflictInfo] = []

    def detect_aggregation_conflict(
        self,
        indicator_name: str,
        source_aggregations: Dict[str, str]
    ) -> Optional[ConflictInfo]:
        """
        检测指定指标的聚合方式冲突

        Args:
            indicator_name: 指标名称
            source_aggregations: 各数据源的聚合方式 {"HIS": "SUM", "QC": "AVG", ...}

        Returns:
            ConflictInfo 如果检测到冲突，否则返回 None
        """
        agg_values = list(source_aggregations.values())

        # 检查是否存在不同的聚合方式
        unique_aggs = set(agg_values)
        if len(unique_aggs) <= 1:
            return None  # 没有冲突

        # 检测冲突的源对
        conflict_pairs = []
        sources = list(source_aggregations.keys())

        for i, source_i in enumerate(sources):
            for source_j in sources[i+1:]:
                if source_aggregations[source_i] != source_aggregations[source_j]:
                    pair = tuple(sorted([source_i, source_j]))
                    conflict_pairs.append(pair)

        # 生成冲突原因说明
        conflict_reasons = self._generate_conflict_reasons(
            source_aggregations,
            conflict_pairs
        )

        # 判断严重程度
        severity = self._determine_severity(source_aggregations, conflict_pairs)

        return ConflictInfo(
            indicator_name=indicator_name,
            source_pairs=conflict_pairs,
            conflict_reasons=conflict_reasons,
            severity=severity
        )

    def _generate_conflict_reasons(
        self,
        source_aggregations: Dict[str, str],
        conflict_pairs: List[Tuple[str, str]]
    ) -> List[str]:
        """
        生成冲突原因说明

        Args:
            source_aggregations: 源聚合方式映射
            conflict_pairs: 冲突源对列表

        Returns:
            冲突原因说明列表
        """
        reasons = []

        for pair in conflict_pairs:
            source_i, source_j = pair
            agg_i = source_aggregations[source_i].upper()
            agg_j = source_aggregations[source_j].upper()

            # 尝试使用预定义解释
            key = tuple(sorted([agg_i.lower(), agg_j.lower()]))
            if key in self.AGGREGATION_CONFLICT_EXPLANATIONS:
                base_reason = self.AGGREGATION_CONFLICT_EXPLANATIONS[key]
                reason = f"{source_i} vs {source_j}：{base_reason}"
                reasons.append(reason)
            else:
                # 通用解释
                reason = f"{source_i} 使用 {agg_i} 方式，{source_j} 使用 {agg_j} 方式"
                reasons.append(reason)

        return reasons

    def _determine_severity(
        self,
        source_aggregations: Dict[str, str],
        conflict_pairs: List[Tuple[str, str]]
    ) -> str:
        """
        判断冲突严重程度

        Args:
            source_aggregations: 源聚合方式映射
            conflict_pairs: 冲突源对列表

        Returns:
            严重程度：HIGH / MEDIUM / LOW
        """
        # 统计各聚合方式的数量
        agg_counts: Dict[str, int] = {}
        for agg in source_aggregations.values():
            agg_counts[agg] = agg_counts.get(agg, 0) + 1

        # 如果存在 3 种及以上不同聚合方式，定为 HIGH
        if len(agg_counts) >= 3:
            return "HIGH"

        # 如果有超过 2 对冲突，定为 HIGH
        if len(conflict_pairs) > 2:
            return "HIGH"

        # 如果有 2 对冲突，定为 MEDIUM
        if len(conflict_pairs) == 2:
            return "MEDIUM"

        return "LOW"

    def generate_caliber_note(
        self,
        conflict_info: ConflictInfo,
        custom_explanations: Optional[Dict[str, str]] = None
    ) -> str:
        """
        生成可读的 caliber_note 说明

        Args:
            conflict_info: 冲突信息
            custom_explanations: 自定义解释（指标名 -> 说明）

        Returns:
            caliber_note 字符串（符合中式实务表述）
        """
        # 检查是否有自定义解释
        if custom_explanations and conflict_info.indicator_name in custom_explanations:
            return custom_explanations[conflict_info.indicator_name]

        # 检查 DSL 中是否有预定义说明
        if self.dsl_loader:
            mapping = self.dsl_loader.get_indicator_mapping(conflict_info.indicator_name)
            if mapping and mapping.description:
                base_desc = mapping.description
            else:
                base_desc = conflict_info.indicator_name
        else:
            base_desc = conflict_info.indicator_name

        # 构建 caliber_note
        note_parts = [f"指标「{base_desc}」存在口径差异："]

        for reason in conflict_info.conflict_reasons:
            note_parts.append(f"  - {reason}")

        note_parts.append(f"严重程度：{conflict_info.severity}")

        return "\n".join(note_parts)

    def detect_all_conflicts(
        self,
        indicators_data: Dict[str, Dict[str, str]]
    ) -> List[ConflictInfo]:
        """
        检测所有指标的聚合冲突

        Args:
            indicators_data: 指标数据 {"指标名": {"HIS": "SUM", "QC": "AVG", ...}}

        Returns:
            所有检测到的冲突列表
        """
        all_conflicts = []

        for indicator_name, source_aggs in indicators_data.items():
            conflict = self.detect_aggregation_conflict(indicator_name, source_aggs)
            if conflict:
                all_conflicts.append(conflict)
                self.conflicts.append(conflict)

        return all_conflicts

    def get_high_severity_conflicts(self) -> List[ConflictInfo]:
        """获取所有高严重程度的冲突"""
        return [c for c in self.conflicts if c.severity == "HIGH"]

    def export_conflict_report(self) -> List[Dict]:
        """
        导出冲突报告为字典列表

        Returns:
            冲突报告列表
        """
        return [
            {
                'indicator_name': c.indicator_name,
                'source_pairs': [f"{p[0]}-{p[1]}" for p in c.source_pairs],
                'conflict_reasons': c.conflict_reasons,
                'severity': c.severity,
                'caliber_note': self.generate_caliber_note(c)
            }
            for c in self.conflicts
        ]


if __name__ == '__main__':
    # 测试冲突检测
    handler = AggregatorConflictHandler()

    # 测试场景：HIS 用 SUM，质控用 AVG
    source_aggs = {
        'HIS': 'SUM',
        'QC': 'AVG',
        'CP': 'AVG',
        'INSURANCE': 'SUM'
    }

    conflict = handler.detect_aggregation_conflict('平均住院日', source_aggs)

    if conflict:
        print(f"检测到冲突 - 严重程度: {conflict.severity}")
        print(f"冲突源对: {conflict.source_pairs}")
        print("冲突原因:")
        for reason in conflict.conflict_reasons:
            print(f"  - {reason}")

        print("\n生成的 caliber_note:")
        print(handler.generate_caliber_note(conflict))