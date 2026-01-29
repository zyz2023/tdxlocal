import struct
import os
import numpy as np
import matplotlib.pyplot as plt
import datetime
from typing import List, Dict, Optional, Tuple

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

class TdxDataAPI:
    def __init__(self, base_path):
        self.base_path = base_path
        self.markets = ['sh', 'sz', 'bj', 'ds']
        self.data_types = {
            'lday': '日线数据',
            'eday': '扩展数据',
            'minline': '分钟线',
            'fzline': '分时线'
        }
    
    def read_day_file(self, market: str, stock_code: str) -> Optional[List[Dict]]:
        file_path = os.path.join(self.base_path, market, 'lday', f'{market}{stock_code}.day')
        
        if not os.path.exists(file_path):
            return None
        
        data = []
        with open(file_path, 'rb') as f:
            while True:
                chunk = f.read(32)
                if len(chunk) < 32:
                    break
                
                date, open_price, high_price, low_price, close_price, amount, volume, reserved = struct.unpack('IIIIIIII', chunk)
                
                date_str = str(date)
               'year': int(date_str[:4]),
                    'month': int(date_str[4:6]),
                    'day': int(date_str[6:8])
                })
                
                data.append({
                    'date': datetime.datetime(year, month, day),
                    'open': open_price / 100,
                    'high': high_price / 100,
                    'low': low_price / 100,
                    'close': close_price / 100,
                    'amount': amount,
                    'volume': volume
                })
        
        return data
    
    def get_all_stocks(self, market: str) -> List[str]:
        lday_path = os.path.join(self.base_path, market, 'lday')
        if not os.path.exists(lday_path):
            return []
        
        stocks = []
        for file in os.listdir(lday_path):
            if file.endswith('.day'):
                stock_code = file.replace(f'{market}', '').replace('.day', '')
                stocks.append(stock_code)
        
        return sorted(stocks)
    
    def get_stock_count(self, market: str) -> int:
        return len(self.get_all_stocks(market))
    
    def get_data_summary(self) -> Dict:
        summary = {}
        for market in self.markets:
            market_path = os.path.join(self.base_path, market)
            if not os.path.exists(market_path):
                continue
            
            summary[market] = {
                'market_name': self._get_market_name(market),
                'data_types': {}
            }
            
            for data_type in self.data_types.keys():
                type_path = os.path.join(market_path, data_type)
                if os.path.exists(type_path):
                    file_count = len([f for f in os.listdir(type_path) if f.endswith('.day')])
                    summary[market]['data_types'][data_type] = {
                        'name': self.data_types[data_type],
                        'file_count': file_count
                    }
        
        return summary
    
    def _get_market_name(self, market: str) -> str:
        names = {
            'sh': '上海证券交易所',
            'sz': '深圳证券交易所',
            'bj': '北京证券交易所',
            'ds': '大宗交易'
        }
        return names.get(market, market.upper())
    
    def search_stocks(self, market: str, keyword: str) -> List[str]:
        stocks = self.get_all_stocks(market)
        return [s for s in stocks if keyword in s]
    
    def get_stock_info(self, market: str, stock_code: str) -> Optional[Dict]:
        data = self.read_day_file(market, stock_code)
        if not data:
            return None
        
        latest = data[-1]
        return {
            'market': market.upper(),
            'code': stock_code,
            'latest_date': latest['date'].strftime('%Y-%m-%d'),
            'open': latest['open'],
            'high': latest['high'],
            'low': latest['low'],
            'close': latest['close'],
            'volume': latest['volume'],
            'amount': latest['amount'],
            'data_count': len(data)
        }
    
    def get_price_range(self, market: str, stock_code: str, days: int = 100) -> Optional[Dict]:
        data = self.read_day_file(market, stock_code)
        if not data:
            return None
        
        recent_data = data[-days:]
        closes = [d['close'] for d in recent_data]
        
        return {
            'high': max(closes),
            'low': min(closes),
            'avg': np.mean(closes),
            'std': np.std(closes)
        }

class TdxMenu:
    def __init__(self, api: TdxDataAPI):
        self.api = api
        self.running = True
    
    def show_main_menu(self):
        print('\n' + '='*60)
        print('通达信数据接口系统')
        print('='*60)
        print('1. 查看数据概览')
        print('2. 查看市场股票列表')
        print('3. 查询股票信息')
        print('4. 搜索股票')
        print('5. 绘制K线图')
        print('6. 批量分析')
        print('0. 退出')
        print('='*60)
    
    def show_data_summary(self):
        summary = self.api.get_data_summary()
        print('\n数据概览:')
        print('-'*60)
        for market, info in summary.items():
            print(f'\n{info["market_name"]} ({market.upper()}):')
            for data_type, type_info in info['data_types'].items():
                print(f'  {type_info["name"]}: {type_info["file_count"]} 个文件')
    
    def show_market_stocks(self):
        print('\n选择市场:')
        print('1. 上海证券交易所 (SH)')
        print('2. 深圳证券交易所 (SZ)')
        print('3. 北京证券交易所 (BJ)')
        print('4. 大宗交易 (DS)')
        
        choice = input('请选择 (1-4): ')
        market_map = {'1': 'sh', '2': 'sz', '3': 'bj', '4': 'ds'}
        
        if choice in market_map:
            market = market_map[choice]
            stocks = self.api.get_all_stocks(market)
            print(f'\n{market.upper()} 市场共有 {len(stocks)} 只股票')
            print('前20只股票:')
            for i, stock in enumerate(stocks[:20], 1):
                print(f'  {i:3d}. {stock}')
        else:
            print('无效选择')
    
    def query_stock_info(self):
        market = input('输入市场代码 (sh/sz/bj/ds): ').lower()
        stock_code = input('输入股票代码: ')
        
        info = self.api.get_stock_info(market, stock_code)
        if info:
            print('\n股票信息:')
            print('-'*40)
            print(f'市场: {info["market"]}')
            print(f'代码: {info["code"]}')
            print(f'最新日期: {info["latest_date"]}')
            print(f'开盘价: {info["open"]:.2f}')
            print(f'最高价: {info["high"]:.2f}')
            print(f'最低价: {info["low"]:.2f}')
            print(f'收盘价: {info["close"]:.2f}')
            print(f'成交量: {info["volume"]}')
            print(f'成交额: {info["amount"]}')
            print(f'数据条数: {info["data_count"]}')
        else:
            print('未找到该股票数据')
    
    def search_stocks(self):
        market = input('输入市场代码 (sh/sz/bj/ds): ').lower()
        keyword = input('输入搜索关键词: ')
        
        results = self.api.search_stocks(market, keyword)
        print(f'\n找到 {len(results)} 只匹配的股票:')
        for i, stock in enumerate(results[:20], 1):
            print(f'  {i:3d}. {stock}')
    
    def plot_candle_chart(self):
        market = input('输入市场代码 (sh/sz/bj/ds): ').lower()
        stock_code = input('输入股票代码: ')
        days = int(input('显示最近多少天的数据 (默认100): ') or '100')
        
        data = self.api.read_day_file(market, stock_code)
        if not data:
            print('未找到该股票数据')
            return
        
        recent_data = data[-days:]
        self._draw_candle_chart(recent_data, f'{market.upper()}{stock_code}')
    
    def _draw_candle_chart(self, data, title):
        fig, ax = plt.subplots(figsize=(12, 6))
        
        dates = [d['date'] for d in data]
        opens = [d['open'] for d in data]
        highs = [d['high'] for d in data]
        lows = [d['low'] for d in data]
        closes = [d['close'] for d in data]
        
        width = 0.6
        
        for i in range(len(dates)):
            if closes[i] >= opens[i]:
                color = 'red'
                lower = opens[i]
                height = closes[i] - opens[i]
            else:
                color = 'green'
                lower = closes[i]
                height = opens[i] - closes[i]
            
            ax.bar(dates[i], height, width, bottom=lower, color=color, edgecolor=color)
            ax.plot([dates[i], dates[i]], [lows[i], highs[i]], color=color, linewidth=1)
        
        ax.set_title(title, fontsize=14)
        ax.set_xlabel('日期', fontsize=12)
        ax.set_ylabel('价格', fontsize=12)
        ax.grid(True, alpha=0.3)
        ax.tick_params(axis='x', rotation=45)
        
        plt.tight_layout()
        filename = f'{title}_chart.png'
        plt.savefig(filename, dpi=150, bbox_inches='tight')
        plt.show()
        print(f'图表已保存为 {filename}')
    
    def batch_analysis(self):
        market = input('输入市场代码 (sh/sz/bj/ds): ').lower()
        count = int(input('分析前多少只股票 (默认10): ') or '10')
        
        stocks = self.api.get_all_stocks(market)[:count]
        print(f'\n分析 {market.upper()} 市场前 {len(stocks)} 只股票:')
        print('-'*80)
        print(f'{'序号':<6}{'代码':<12}{'日期':<12}{'收盘价':<10}{'成交量':<12}{'数据量':<8}')
        print('-'*80)
        
        for i, stock in enumerate(stocks, 1):
            info = self.api.get_stock_info(market, stock)
            if info:
                print(f'{i:<6}{info["code"]:<12}{info["latest_date"]:<12}'
                      f'{info["close"]:<10.2f}{info["volume"]:<12}{info["data_count"]:<8}')
    
    def run(self):
        while self.running:
            self.show_main_menu()
            choice = input('请选择操作 (0-6): ')
            
            if choice == '1':
                self.show_data_summary()
            elif choice == '2':
                self.show_market_stocks()
            elif choice == '3':
                self.query_stock_info()
            elif choice == '4':
                self.search_stocks()
            elif choice == '5':
                self.plot_candle_chart()
            elif choice == '6':
                self.batch_analysis()
            elif choice == '0':
                self.running = False
                print('再见！')
            else:
                print('无效选择，请重新输入')

def main():
    base_path = r'D:\zd_zxjtzq_gm\vipdoc'
    api = TdxDataAPI(base_path)
    menu = TdxMenu(api)
    menu.run()

if __name__ == '__main__':
    main()
