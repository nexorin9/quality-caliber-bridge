"""
CSV Reader Module - 读取 HIS/质控/临床路径/医保 4 个 CSV 文件
"""
import pandas as pd
from pathlib import Path
from typing import Dict


class CsvReader:
    """读取 4 个数据源 CSV 文件并返回统一数据结构"""

    def __init__(self, his_path: str, qc_path: str, cp_path: str, insurance_path: str):
        """
        初始化 CSV 读取器

        Args:
            his_path: HIS 指标 CSV 路径
            qc_path: 质控系统 CSV 路径
            cp_path: 临床路径 CSV 路径
            insurance_path: 医保 CSV 路径
        """
        self.his_path = Path(his_path)
        self.qc_path = Path(qc_path)
        self.cp_path = Path(cp_path)
        self.insurance_path = Path(insurance_path)

    def _read_single(self, path: Path) -> pd.DataFrame:
        """读取单个 CSV 文件并校验存在性"""
        if not path.exists():
            raise FileNotFoundError(f"CSV 文件不存在: {path}")
        return pd.read_csv(path)

    def read_his(self) -> pd.DataFrame:
        """读取 HIS 指标 CSV"""
        df = self._read_single(self.his_path)
        df['source'] = 'HIS'
        return df

    def read_qc(self) -> pd.DataFrame:
        """读取质控系统 CSV"""
        df = self._read_single(self.qc_path)
        df['source'] = 'QC'
        return df

    def read_cp(self) -> pd.DataFrame:
        """读取临床路径 CSV"""
        df = self._read_single(self.cp_path)
        df['source'] = 'CP'
        return df

    def read_insurance(self) -> pd.DataFrame:
        """读取医保 CSV"""
        df = self._read_single(self.insurance_path)
        df['source'] = 'INSURANCE'
        return df

    def read_all(self) -> Dict[str, pd.DataFrame]:
        """
        读取全部 4 个 CSV 文件

        Returns:
            Dict with keys: 'his', 'qc', 'cp', 'insurance'
        """
        return {
            'his': self.read_his(),
            'qc': self.read_qc(),
            'cp': self.read_cp(),
            'insurance': self.read_insurance()
        }