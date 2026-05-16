"""
Field Mapper Module - 指标名称标准化、科室编码映射、字段重命名
"""
import pandas as pd
from typing import Dict, Optional


# 默认指标名称映射表（可配置化）
DEFAULT_INDICATOR_MAPPING: Dict[str, str] = {
    '医院感染发生率': 'INFECT_RATE',
    '医院感染': 'INFECT_RATE',
    '感染发生率': 'INFECT_RATE',
    '手术并发症率': 'COMP_RATE',
    '手术并发症': 'COMP_RATE',
    '并发症率': 'COMP_RATE',
    '平均住院日': 'AVG_STAY',
    '平均住院天数': 'AVG_STAY',
    '住院日': 'AVG_STAY',
    '床位使用率': 'BED_OCCUPY_RATE',
    '床位使用': 'BED_OCCUPY_RATE',
    '药品比例': 'DRUG_RATIO',
    '药占比': 'DRUG_RATIO',
    '耗占比': 'MATERIAL_RATIO',
    '耗材比例': 'MATERIAL_RATIO',
    '平均住院费用': 'AVG_COST',
    '均次费用': 'AVG_COST',
    '门诊人次': 'OUTPATIENT_COUNT',
    '住院人次': 'INPATIENT_COUNT',
    '急诊人次': 'EMERGENT_COUNT',
    '死亡率': 'MORTALITY_RATE',
    '病死率': 'MORTALITY_RATE',
}

# 默认科室编码映射（可配置化）
DEFAULT_DEPT_MAPPING: Dict[str, str] = {
    '内科': 'INT',
    '外科': 'SUR',
    '儿科': 'PED',
    '妇产科': 'OBG',
    '骨科': 'ORT',
    '神经科': 'NEU',
    '心内科': 'CARD',
    '消化科': 'GI',
    '呼吸科': 'RESP',
    '肿瘤科': 'ONCO',
    'ICU': 'ICU',
    '急诊科': 'ERM',
    '麻醉科': 'ANE',
}


class FieldMapper:
    """字段标准化映射器"""

    def __init__(self, indicator_mapping: Optional[Dict[str, str]] = None,
                 dept_mapping: Optional[Dict[str, str]] = None):
        """
        初始化字段映射器

        Args:
            indicator_mapping: 指标名称映射表，None 时使用默认映射
            dept_mapping: 科室编码映射表，None 时使用默认映射
        """
        self.indicator_mapping = indicator_mapping or DEFAULT_INDICATOR_MAPPING
        self.dept_mapping = dept_mapping or DEFAULT_DEPT_MAPPING

    def normalize_indicator_name(self, name: str) -> str:
        """
        将中文指标名称标准化为英文标识符

        Args:
            name: 原始指标名称

        Returns:
            标准化后的英文标识符，如 'INFECT_RATE'
        """
        if not isinstance(name, str):
            return 'UNKNOWN'

        name = name.strip()

        # 先查找精确匹配
        if name in self.indicator_mapping:
            return self.indicator_mapping[name]

        # 模糊匹配：遍历映射表找包含关系
        for key, value in self.indicator_mapping.items():
            if key in name or name in key:
                return value

        # 未找到匹配，返回原始名称的大写形式
        return name.upper().replace(' ', '_').replace('（', '(').replace('）', ')')

    def map_department_code(self, dept_name: str) -> str:
        """
        将科室名称映射为标准编码

        Args:
            dept_name: 科室名称

        Returns:
            标准化的科室编码
        """
        if not isinstance(dept_name, str):
            return 'UNK'

        dept_name = dept_name.strip()

        if dept_name in self.dept_mapping:
            return self.dept_mapping[dept_name]

        # 模糊匹配
        for key, value in self.dept_mapping.items():
            if key in dept_name or dept_name in key:
                return value

        # 未找到，返回前4位拼音首字母（简化处理）
        return dept_name[:4].upper()

    def rename_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        将 DataFrame 列名重命名为统一输出字段名

        统一输出字段：indicator_name, hospital_name, period, department, value

        Args:
            df: 原始 DataFrame

        Returns:
            重命名后的 DataFrame
        """
        # 定义列名映射（支持多种可能的原始列名）
        column_mapping: Dict[str, str] = {
            # 指标名称
            '指标名称': 'indicator_name',
            '指标名': 'indicator_name',
            '指标': 'indicator_name',
            'indicator': 'indicator_name',
            'name': 'indicator_name',
            # 医院名称
            '医院名称': 'hospital_name',
            '医院': 'hospital_name',
            'hospital': 'hospital_name',
            # 期间/周期
            '期间': 'period',
            '周期': 'period',
            'period': 'period',
            '日期': 'period',
            'time': 'period',
            # 科室
            '科室': 'department',
            '科室名称': 'department',
            'department': 'department',
            'dept': 'department',
            # 数值
            '值': 'value',
            '数值': 'value',
            'value': 'value',
            'count': 'value',
            'rate': 'value',
        }

        df = df.copy()

        # 重命名列
        for old_col, new_col in column_mapping.items():
            if old_col in df.columns:
                df = df.rename(columns={old_col: new_col})

        # 对 indicator_name 列进行标准化
        if 'indicator_name' in df.columns:
            df['indicator_name'] = df['indicator_name'].apply(self.normalize_indicator_name)

        # 对 department 列进行编码映射
        if 'department' in df.columns:
            df['department'] = df['department'].apply(self.map_department_code)

        return df

    def apply_mapping(self, data: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
        """
        对多个数据源应用字段映射

        Args:
            data: 包含 'his', 'qc', 'cp', 'insurance' 的字典

        Returns:
            映射后的数据字典
        """
        result = {}
        for key, df in data.items():
            result[key] = self.rename_fields(df)
        return result