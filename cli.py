"""
CLI Module - 命令行接口
使用 argparse 实现命令行参数解析
"""
import argparse
import sys
from pathlib import Path
from typing import Optional


def create_argument_parser() -> argparse.ArgumentParser:
    """
    创建 CLI 参数解析器

    Returns:
        配置好的 ArgumentParser
    """
    parser = argparse.ArgumentParser(
        prog='quality-caliber-bridge',
        description='质控指标口径对账工具 - 多系统数据口径对齐与差异检测',
        epilog='''
示例用法:
  python cli.py --his data/his.csv --qc data/qc.csv --cp data/cp.csv --insurance data/ins.csv
  python cli.py --his data/his.csv --qc data/qc.csv --cp data/cp.csv --insurance data/ins.csv --threshold 3.0
  python cli.py --his data/his.csv --qc data/qc.csv --cp data/cp.csv --insurance data/ins.csv --rule-yaml my_rules.yaml
        ''',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    # 必需参数：4 个 CSV 路径
    parser.add_argument(
        '--his',
        required=True,
        help='HIS 指标 CSV 文件路径（必需）'
    )

    parser.add_argument(
        '--qc',
        required=True,
        help='质控系统 CSV 文件路径（必需）'
    )

    parser.add_argument(
        '--cp',
        required=True,
        help='临床路径 CSV 文件路径（必需）'
    )

    parser.add_argument(
        '--insurance',
        required=True,
        help='医保系统 CSV 文件路径（必需）'
    )

    # 可选参数
    parser.add_argument(
        '--output-dir',
        default='./output',
        help='输出目录路径（默认：./output）'
    )

    parser.add_argument(
        '--rule-yaml',
        default=None,
        help='规则 DSL YAML 文件路径（默认：使用内置默认规则）'
    )

    parser.add_argument(
        '--threshold',
        type=float,
        default=5.0,
        help='差异阈值百分比（默认：5.0）'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='开启 DEBUG 日志级别'
    )

    parser.add_argument(
        '--word-template',
        default=None,
        help='自定义 Word 模板文件路径（可选）'
    )

    parser.add_argument(
        '--hospital-name',
        default='某医院',
        help='医院名称（用于报告中，默认：某医院）'
    )

    parser.add_argument(
        '--chunk-size',
        type=int,
        default=5000,
        help='大文件处理分块大小（默认：5000）'
    )

    parser.add_argument(
        '--no-word',
        action='store_true',
        help='仅输出 CSV，不生成 Word 文档'
    )

    parser.add_argument(
        '--version',
        action='version',
        version='%(prog)s 1.0.0'
    )

    return parser


def validate_arguments(args: argparse.Namespace) -> Optional[str]:
    """
    验证 CLI 参数有效性

    Args:
        args: 解析后的参数

    Returns:
        错误信息字符串，验证通过则返回 None
    """
    # 检查 CSV 文件是否存在
    csv_files = {
        'HIS': args.his,
        '质控': args.qc,
        '临床路径': args.cp,
        '医保': args.insurance
    }

    for name, path in csv_files.items():
        if not Path(path).exists():
            return f"错误：{name} CSV 文件不存在: {path}"

    # 检查阈值范围
    if args.threshold <= 0:
        return "错误：阈值必须大于 0"

    if args.threshold > 100:
        return "错误：阈值不能超过 100%"

    # 检查输出目录
    output_dir = Path(args.output_dir)
    if not output_dir.exists():
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            return f"错误：无法创建输出目录: {e}"

    # 检查规则 YAML（如果指定）
    if args.rule_yaml and not Path(args.rule_yaml).exists():
        return f"错误：规则 YAML 文件不存在: {args.rule_yaml}"

    # 检查 Word 模板（如果指定）
    if args.word_template and not Path(args.word_template).exists():
        return f"错误：Word 模板文件不存在: {args.word_template}"

    return None


def print_banner():
    """打印工具 Banner"""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║          质控指标口径对账工具 (Quality Caliber Bridge)        ║
║                                                              ║
║  多系统数据口径对齐 · 差异检测 · 会签文档生成                  ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def parse_arguments() -> Optional[argparse.Namespace]:
    """
    解析命令行参数

    Returns:
        解析后的参数，失败返回 None
    """
    parser = create_argument_parser()

    try:
        args = parser.parse_args()
    except SystemExit:
        # --help 或 --version 导致退出
        return None

    # 验证参数
    error = validate_arguments(args)
    if error:
        print(f"\n{error}\n", file=sys.stderr)
        return None

    return args


def run_main(args: argparse.Namespace) -> int:
    """
    CLI 主流程：CSV 读取 → 字段映射 → DSL 规则加载 → 口径对齐 → 差异计算 → CSV/Word 输出

    Args:
        args: 解析后的参数

    Returns:
        0 成功，1 失败
    """
    try:
        # 1. CSV 读取
        from src.parser.csv_reader import CsvReader
        from src.parser.field_mapper import FieldMapper
        from src.engine.dsl_loader import DslLoader, create_default_dsl
        from src.engine.caliber_engine import CaliberEngine
        from src.engine.aggregator import AggregatorConflictHandler
        from src.engine.diff_calculator import DiffCalculator
        from src.output.ledger_writer import LedgerWriter
        from src.output.word_generator import WordGenerator
        from src.output.data_quality_report import DataQualityReporter
        import tempfile
        import yaml

        print(f"\n[1/7] 读取 CSV 文件...")
        csv_reader = CsvReader(args.his, args.qc, args.cp, args.insurance)
        data = csv_reader.read_all()
        print(f"  读取完成：HIS={len(data['his'])}行, QC={len(data['qc'])}行, CP={len(data['cp'])}行, INSURANCE={len(data['insurance'])}行")

        # 2. 字段映射
        print(f"\n[2/7] 执行字段标准化映射...")
        field_mapper = FieldMapper()
        mapped_data = field_mapper.apply_mapping(data)
        print(f"  字段映射完成")

        # 3. DSL 规则加载
        print(f"\n[3/7] 加载口径映射规则...")
        if args.rule_yaml:
            dsl_loader = DslLoader(args.rule_yaml)
            dsl_loader.load_rules()
        else:
            # 使用内置默认规则
            default_dsl = create_default_dsl()
            with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
                yaml.dump(default_dsl, f, allow_unicode=True, default_flow_style=False)
                temp_path = f.name
            dsl_loader = DslLoader(temp_path)
            dsl_loader.load_rules()
            print(f"  使用内置默认规则")

        print(f"  规则加载完成：{len(dsl_loader.get_all_indicators())} 个指标映射")

        # 4. 口径对齐
        print(f"\n[4/7] 执行口径对齐...")
        engine = CaliberEngine(dsl_loader)
        aligned_df = engine.align_sources(mapped_data)
        print(f"  对齐完成：{len(aligned_df)} 行数据")

        # 5. 差异计算
        print(f"\n[5/7] 计算差异百分比...")
        diff_calc = DiffCalculator(threshold=args.threshold)
        diff_results = diff_calc.calculate_all_diffs(aligned_df)
        stats = diff_calc.get_summary_stats()
        print(f"  差异检测完成：总计 {stats['total']} 个指标")
        print(f"    - 超过阈值：{stats['anomaly_count']} 个")
        print(f"    - 高严重程度：{stats['high_severity_count']} 个")
        print(f"    - 平均差异：{stats['avg_diff_pct']}%")
        print(f"    - 最大差异：{stats['max_diff_pct']}%")

        # 准备台账数据
        ledger_data = aligned_df.copy()
        ledger_data['diff_pct'] = [r.diff_pct for r in diff_results]
        ledger_data['caliber_note'] = ['' for _ in diff_results]  # 后续可填充
        ledger_data['hospital_name'] = args.hospital_name

        # 6. CSV 输出
        print(f"\n[6/7] 输出台账对照表 CSV...")
        ledger_writer = LedgerWriter(output_dir=args.output_dir)
        ledger_path = ledger_writer.write_ledger(ledger_data, hospital_name=args.hospital_name)
        print(f"  台账已写入：{ledger_path}")

        # 7. Word 输出（可选）
        if not args.no_word:
            print(f"\n[7/7] 生成会签版 Word 文档...")
            word_gen = WordGenerator(template_path=args.word_template)

            # 准备 Word 数据
            word_data = [
                {
                    'indicator_name': r.indicator_name,
                    'department': r.department,
                    'period': r.period,
                    'his_value': r.his_value,
                    'qc_system_value': r.qc_system_value,
                    'cp_system_value': r.cp_system_value,
                    'insurance_value': r.insurance_value,
                    'diff_pct': r.diff_pct,
                    'severity': r.severity
                }
                for r in diff_results
            ]

            word_output = str(Path(args.output_dir) / 'caliber_report.docx')
            word_gen.generate_document(
                data=word_data,
                caliber_notes=[],
                summary=stats,
                output_path=word_output,
                hospital_name=args.hospital_name,
                period=args.his.split('/')[-1].split('.')[0] if args.his else ''
            )
            print(f"  Word 文档已生成：{word_output}")

        # 打印最终摘要
        print(f"\n{'='*50}")
        print(f"执行完成！")
        print(f"  输出目录：{args.output_dir}")
        print(f"  检测到 {stats['anomaly_count']} 个超过阈值（>{args.threshold}%）的差异")
        if stats['high_severity_count'] > 0:
            print(f"  ⚠️  有 {stats['high_severity_count']} 个高严重程度差异需要关注")
        print(f"{'='*50}\n")

        return 0

    except Exception as e:
        print(f"\n❌ 执行失败：{e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    # 测试 CLI
    print_banner()
    args = parse_arguments()

    if args:
        exit_code = run_main(args)
        sys.exit(exit_code)
    else:
        print("\n参数解析失败")
        sys.exit(1)