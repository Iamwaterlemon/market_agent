from typing import Dict, List, Optional
import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)


class BacktestAnalyzer:
    def analyze(self, result) -> Dict:
        return {
            'initial_capital': result.initial_capital,
            'final_value': result.final_value,
            'total_return': result.total_return,
            'total_return_pct': result.total_return_pct * 100,
            'max_drawdown': result.max_drawdown * 100,
            'sharpe_ratio': result.sharpe_ratio,
            'win_rate': result.win_rate * 100,
            'profit_factor': result.profit_factor,
            'total_trades': len(result.trades),
            'total_positions': len(result.positions)
        }

    def generate_report(self, result) -> str:
        analysis = self.analyze(result)

        lines = [
            "=" * 50,
            "回测分析报告",
            "=" * 50,
            f"初始资金: {analysis['initial_capital']:,.2f}",
            f"最终价值: {analysis['final_value']:,.2f}",
            f"总收益: {analysis['total_return']:,.2f} ({analysis['total_return_pct']:.2f}%)",
            f"",
            f"最大回撤: {analysis['max_drawdown']:.2f}%",
            f"夏普比率: {analysis['sharpe_ratio']:.2f}",
            f"胜率: {analysis['win_rate']:.2f}%",
            f"盈亏比: {analysis['profit_factor']:.2f}",
            f"",
            f"总交易次数: {analysis['total_trades']}",
            f"持仓股票数: {analysis['total_positions']}",
            "=" * 50,
        ]

        return '\n'.join(lines)

    def compare_strategies(self, results: Dict[str, 'BacktestResult']) -> pd.DataFrame:
        data = []
        for name, result in results.items():
            data.append({
                'strategy': name,
                'return_pct': result.total_return_pct * 100,
                'max_drawdown': result.max_drawdown * 100,
                'sharpe': result.sharpe_ratio,
                'win_rate': result.win_rate * 100,
                'profit_factor': result.profit_factor,
                'trades': len(result.trades)
            })

        df = pd.DataFrame(data)
        return df.sort_values('return_pct', ascending=False)

    def get_monthly_returns(self, result) -> pd.DataFrame:
        if not result.daily_values:
            return pd.DataFrame()

        df = pd.DataFrame(result.daily_values)
        df['date'] = pd.to_datetime(df['date'])
        df['month'] = df['date'].dt.to_period('M')
        df['returns'] = df['total_value'].pct_change()

        monthly = df.groupby('month')['returns'].sum() * 100
        return monthly.reset_index()

    def get_metrics_dataframe(self, result) -> pd.DataFrame:
        if not result.daily_values:
            return pd.DataFrame()

        return pd.DataFrame(result.daily_values)


backtest_analyzer = BacktestAnalyzer()
