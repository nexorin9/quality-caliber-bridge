"""
Diff Calculator Module - 差异百分比计算与阈值标红
计算各源之间的差异百分比，标记差异 > 5% 的指标为可疑
"""
import pandas as pd
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

from src.engine.aggregator import AggregatorConflictHandler


@dataclass
class DiffResult:
    """差异计算结果"""
    indicator_name: str
    period: str
    department: str
    his_value: Optional[float]
    qc_system_value: Optional[float]
    cp_system_value: Optional[float]
    insurance_value: Optional[float]
    diff_pct: float  # 差异百分比
    is_anomaly: bool  # 是否超过阈值
    severity: str  # 差异严重程度：HIGH / MEDIUM / LOW


class DiffCalculator:
    """差异百分比计算器"""

    # 默认阈值（可配置）
    DEFAULT_THRESHOLD = 5.0  # 5%

    def __init__(self, threshold: float = DEFAULT_THRESHOLD):
        """
        初始化差异计算器

        Args:
            threshold: 差异阈值百分比，默认 5.0%
        """
        self.threshold = threshold
        self.results: List[DiffResult] = []

    def calculate_diff_pct(
        self,
        value1: Optional[float],
        value2: Optional[float],
        reference_value: Optional[float] = None
    ) -> float:
        """
        计算两个值之间的差异百分比

        Args:
            value1: 值1
            value2: 值2
            reference_value: 参考值（用于计算相对差异）

        Returns:
            差异百分比（0-100）
        """
        if value1 is None or value2 is None:
            return 0.0

        if value1 == 0 and value2 == 0:
            return 0.0

        if value2 == 0:
            # 当被比较的值为 0 时，差异视为 100%（非零 vs 零）
            return 100.0

        # 使用 reference_value 或 value2 作为分母
        denom = reference_value if reference_value is not None else value2
        if denom == 0:
            denom = value2 if value2 != 0 else 1

        diff = abs(value1 - value2)
        diff_pct = (diff / abs(denom)) * 100

        return round(diff_pct, 2)

    def calculate_pairwise_diffs(
        self,
        row: pd.Series,
        reference_col: str = 'his_value'
    ) -> Dict[str, float]:
        """
        计算一对值之间的差异

        Args:
            row: DataFrame 行
            reference_col: 参考列名

        Returns:
            各源与参考值的差异字典
        """
        diffs = {}

        value_cols = ['his_value', 'qc_system_value', 'cp_system_value', 'insurance_value']
        reference_val = row.get(reference_col)

        for col in value_cols:
            if col != reference_col:
                other_val = row.get(col)
                if reference_val is not None and other_val is not None:
                    diffs[col] = self.calculate_diff_pct(reference_val, other_val)
                else:
                    diffs[col] = 0.0

        return diffs

    def flag_anomalies(
        self,
        df: pd.DataFrame,
        threshold: Optional[float] = None
    ) -> pd.DataFrame:
        """
        标记超过阈值的异常行为

        Args:
            df: 对齐后的 DataFrame
            threshold: 可选的覆盖阈值

        Returns:
            添加了异常标记的 DataFrame
        """
        threshold = threshold or self.threshold
        df = df.copy()

        # 计算各源与 HIS 的差异百分比
        df['his_qc_diff'] = df.apply(
            lambda r: self.calculate_diff_pct(r.get('his_value'), r.get('qc_system_value')),
            axis=1
        )
        df['his_cp_diff'] = df.apply(
            lambda r: self.calculate_diff_pct(r.get('his_value'), r.get('cp_system_value')),
            axis=1
        )
        df['his_insurance_diff'] = df.apply(
            lambda r: self.calculate_diff_pct(r.get('his_value'), r.get('insurance_value')),
            axis=1
        )

        # 取最大差异
        diff_cols = ['his_qc_diff', 'his_cp_diff', 'his_insurance_diff']
        df['max_diff_pct'] = df[diff_cols].max(axis=1)

        # 标记异常
        df['is_anomaly'] = df['max_diff_pct'] > threshold

        # 标记严重程度
        def get_severity(diff):
            if diff > threshold * 2:  # 超过阈值的 2 倍
                return 'HIGH'
            elif diff > threshold:
                return 'MEDIUM'
            else:
                return 'LOW'

        df['severity'] = df['max_diff_pct'].apply(get_severity)

        return df

    def calculate_all_diffs(
        self,
        aligned_df: pd.DataFrame,
        reference_source: str = 'his_value'
    ) -> List[DiffResult]:
        """
        计算所有行的差异

        Args:
            aligned_df: 对齐后的 DataFrame
            reference_source: 参考数据源

        Returns:
            差异结果列表
        """
        results = []

        for _, row in aligned_df.iterrows():
            # 计算各源与参考源的差异
            diff_pct = 0.0
            his_val = row.get('his_value')
            qc_val = row.get('qc_system_value')
            cp_val = row.get('cp_system_value')
            insurance_val = row.get('insurance_value')

            # 以 HIS 为参考计算最大差异
            if his_val is not None:
                max_diff = 0.0
                for val in [qc_val, cp_val, insurance_val]:
                    if val is not None:
                        diff = self.calculate_diff_pct(his_val, val)
                        max_diff = max(max_diff, diff)
                diff_pct = max_diff

            # 判断是否异常
            is_anomaly = diff_pct > self.threshold

            # 确定严重程度
            severity = 'LOW'
            if is_anomaly:
                if diff_pct > self.threshold * 2:
                    severity = 'HIGH'
                else:
                    severity = 'MEDIUM'

            result = DiffResult(
                indicator_name=row.get('indicator_name', ''),
                period=row.get('period', ''),
                department=row.get('department', ''),
                his_value=his_val,
                qc_system_value=qc_val,
                cp_system_value=cp_val,
                insurance_value=insurance_val,
                diff_pct=diff_pct,
                is_anomaly=is_anomaly,
                severity=severity
            )
            results.append(result)

        self.results = results
        return results

    def get_anomaly_indicators(self) -> List[str]:
        """获取所有异常指标的名称列表"""
        return list(set(r.indicator_name for r in self.results if r.is_anomaly))

    def get_high_severity_indicators(self) -> List[str]:
        """获取所有高严重程度指标的名称列表"""
        return list(set(r.indicator_name for r in self.results if r.severity == 'HIGH'))

    def export_diff_report(self) -> pd.DataFrame:
        """
        导出差异报告为 DataFrame

        Returns:
            差异报告 DataFrame
        """
        if not self.results:
            return pd.DataFrame()

        return pd.DataFrame([
            {
                'indicator_name': r.indicator_name,
                'period': r.period,
                'department': r.department,
                'his_value': r.his_value,
                'qc_system_value': r.qc_system_value,
                'cp_system_value': r.cp_system_value,
                'insurance_value': r.insurance_value,
                'diff_pct': r.diff_pct,
                'is_anomaly': r.is_anomaly,
                'severity': r.severity
            }
            for r in self.results
        ])

    def get_summary_stats(self) -> Dict:
        """
        获取差异统计摘要

        Returns:
            统计摘要字典
        """
        if not self.results:
            return {
                'total': 0,
                'anomaly_count': 0,
                'high_severity_count': 0,
                'medium_severity_count': 0,
                'low_severity_count': 0,
                'avg_diff_pct': 0.0,
                'max_diff_pct': 0.0
            }

        total = len(self.results)
        anomaly_count = sum(1 for r in self.results if r.is_anomaly)
        high_count = sum(1 for r in self.results if r.severity == 'HIGH')
        medium_count = sum(1 for r in self.results if r.severity == 'MEDIUM')
        low_count = sum(1 for r in self.results if r.severity == 'LOW')

        diff_pcts = [r.diff_pct for r in self.results]
        avg_diff = sum(diff_pcts) / len(diff_pcts) if diff_pcts else 0
        max_diff = max(diff_pcts) if diff_pcts else 0

        return {
            'total': total,
            'anomaly_count': anomaly_count,
            'high_severity_count': high_count,
            'medium_severity_count': medium_count,
            'low_severity_count': low_count,
            'avg_diff_pct': round(avg_diff, 2),
            'max_diff_pct': round(max_diff, 2)
        }


if __name__ == '__main__':
    # 测试差异计算
    calculator = DiffCalculator(threshold=5.0)

    # 测试 calculate_diff_pct
    print("差异百分比测试:")
    print(f"  (2.85, 2.90) -> {calculator.calculate_diff_pct(2.85, 2.90)}%")
    print(f"  (2.85, 3.05) -> {calculator.calculate_diff_pct(2.85, 3.05)}%")
    print(f"  (100, 110) -> {calculator.calculate_diff_pct(100, 110)}%")

    # 测试 flag_anomalies
    test_df = pd.DataFrame({
        'indicator_name': ['INFECT_RATE', 'COMP_RATE'],
        'period': ['2025-Q1', '2025-Q1'],
        'department': ['内科', '外科'],
        'his_value': [2.85, 3.12],
        'qc_system_value': [2.90, 3.05],
        'cp_system_value': [2.88, 3.10],
        'insurance_value': [2.92, 3.08]
    })

    flagged = calculator.flag_anomalies(test_df)
    print("\n标记异常结果:")
    print(flagged[['indicator_name', 'max_diff_pct', 'is_anomaly', 'severity']])