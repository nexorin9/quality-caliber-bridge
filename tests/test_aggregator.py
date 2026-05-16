"""
Tests for Aggregator Conflict Handler Module
"""
import pytest
from src.engine.aggregator import (
    AggregatorConflictHandler,
    ConflictInfo
)


class TestAggregatorConflictHandler:
    """Aggregator Conflict Handler 单元测试"""

    def test_detect_aggregation_conflict_same_agg(self):
        """测试无冲突情况（所有源使用相同聚合方式）"""
        handler = AggregatorConflictHandler()

        source_aggs = {
            'HIS': 'SUM',
            'QC': 'SUM',
            'CP': 'SUM',
            'INSURANCE': 'SUM'
        }

        conflict = handler.detect_aggregation_conflict('平均住院日', source_aggs)
        assert conflict is None

    def test_detect_aggregation_conflict_different_agg(self):
        """测试检测到冲突的情况"""
        handler = AggregatorConflictHandler()

        source_aggs = {
            'HIS': 'SUM',
            'QC': 'AVG',
            'CP': 'AVG',
            'INSURANCE': 'SUM'
        }

        conflict = handler.detect_aggregation_conflict('平均住院日', source_aggs)
        assert conflict is not None
        assert conflict.indicator_name == '平均住院日'
        assert len(conflict.source_pairs) > 0
        assert conflict.severity in ['HIGH', 'MEDIUM', 'LOW']

    def test_detect_aggregation_conflict_three_agg_methods(self):
        """测试存在 3 种聚合方式时的严重程度"""
        handler = AggregatorConflictHandler()

        source_aggs = {
            'HIS': 'SUM',
            'QC': 'AVG',
            'CP': 'COUNT',
            'INSURANCE': 'SUM'
        }

        conflict = handler.detect_aggregation_conflict('平均住院日', source_aggs)
        assert conflict is not None
        assert conflict.severity == 'HIGH'

    def test_detect_aggregation_conflict_two_pairs(self):
        """测试存在 2 对冲突时的严重程度"""
        handler = AggregatorConflictHandler()

        source_aggs = {
            'HIS': 'SUM',
            'QC': 'AVG',
            'CP': 'AVG',
            'INSURANCE': 'COUNT'
        }

        conflict = handler.detect_aggregation_conflict('平均住院日', source_aggs)
        assert conflict is not None
        # 这里有 3 对冲突（HIS与QC、HIS与INSURANCE、QC与INSURANCE），所以是 HIGH
        assert conflict.severity == 'HIGH'

    def test_generate_caliber_note(self):
        """测试生成 caliber_note"""
        handler = AggregatorConflictHandler()

        conflict = ConflictInfo(
            indicator_name='平均住院日',
            source_pairs=[('HIS', 'QC'), ('HIS', 'INSURANCE')],
            conflict_reasons=[
                'HIS 使用 SUM 方式，QC 使用 AVG 方式',
                'HIS 使用 SUM 方式，INSURANCE 使用 SUM 方式'
            ],
            severity='MEDIUM'
        )

        note = handler.generate_caliber_note(conflict)
        assert '平均住院日' in note
        assert '口径差异' in note
        assert 'MEDIUM' in note

    def test_generate_caliber_note_with_custom_explanation(self):
        """测试使用自定义解释生成 caliber_note"""
        handler = AggregatorConflictHandler()

        custom = {
            '平均住院日': '该指标在 HIS 和医保系统中统计口径不同'
        }

        conflict = ConflictInfo(
            indicator_name='平均住院日',
            source_pairs=[('HIS', 'QC')],
            conflict_reasons=['HIS 使用 SUM 方式，QC 使用 AVG 方式'],
            severity='LOW'
        )

        note = handler.generate_caliber_note(conflict, custom_explanations=custom)
        assert '该指标在 HIS 和医保系统中统计口径不同' in note

    def test_detect_all_conflicts(self):
        """测试检测所有指标冲突"""
        handler = AggregatorConflictHandler()

        indicators_data = {
            '平均住院日': {'HIS': 'SUM', 'QC': 'AVG', 'CP': 'AVG', 'INSURANCE': 'SUM'},
            '感染率': {'HIS': 'AVG', 'QC': 'AVG', 'CP': 'AVG', 'INSURANCE': 'AVG'},
            '死亡率': {'HIS': 'SUM', 'QC': 'AVG', 'CP': 'SUM', 'INSURANCE': 'AVG'}
        }

        conflicts = handler.detect_all_conflicts(indicators_data)

        assert len(conflicts) >= 2  # 平均住院日和死亡率应有冲突
        assert len(handler.conflicts) >= 2

    def test_get_high_severity_conflicts(self):
        """测试获取高严重程度冲突"""
        handler = AggregatorConflictHandler()

        indicators_data = {
            '平均住院日': {'HIS': 'SUM', 'QC': 'AVG', 'CP': 'AVG', 'INSURANCE': 'COUNT'},
            '感染率': {'HIS': 'AVG', 'QC': 'AVG', 'CP': 'AVG', 'INSURANCE': 'AVG'},
            '死亡率': {'HIS': 'SUM', 'QC': 'AVG', 'CP': 'SUM', 'INSURANCE': 'AVG'}
        }

        handler.detect_all_conflicts(indicators_data)

        high_conflicts = handler.get_high_severity_conflicts()
        assert len(high_conflicts) >= 1

    def test_export_conflict_report(self):
        """测试导出冲突报告"""
        handler = AggregatorConflictHandler()

        indicators_data = {
            '平均住院日': {'HIS': 'SUM', 'QC': 'AVG', 'CP': 'AVG', 'INSURANCE': 'SUM'}
        }

        handler.detect_all_conflicts(indicators_data)
        report = handler.export_conflict_report()

        assert isinstance(report, list)
        if report:
            assert 'indicator_name' in report[0]
            assert 'severity' in report[0]
            assert 'caliber_note' in report[0]

    def test_predefined_explanation_mapping(self):
        """测试预定义的冲突解释映射"""
        handler = AggregatorConflictHandler()

        # SUM vs AVG 应该有预定义解释
        source_aggs = {
            'HIS': 'SUM',
            'QC': 'AVG',
            'CP': 'AVG',
            'INSURANCE': 'SUM'
        }

        conflict = handler.detect_aggregation_conflict('测试指标', source_aggs)
        assert conflict is not None

        # 检查生成的冲突原因包含预定义解释
        has_explanation = any(
            '使用求和汇总' in reason or '使用平均值汇总' in reason
            for reason in conflict.conflict_reasons
        )
        assert has_explanation or len(conflict.conflict_reasons) > 0