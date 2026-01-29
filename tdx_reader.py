import struct
import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.dates import DateFormatter, MonthLocator
import datetime
from matplotlib import font_manager

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

class TdxDayReader:
    def __init__(self, base_path):
        self.base_path = base_path
    
    def read_day_file(self, market, stock_code):
        file_path = os.path.join(self.base_path, market, 'lday', f'{market}{stock_code}.day')
        
        if not os.path.exists(file_path):
            print(f'文件不存在: {file_path}')
            return None
        
        data = []
        with open(file_path, 'rb') as f:
            while True:
                chunk = f.read(32)
                if len(chunk) < 32:
                    break
                
                date, open_price, high_price, low_price, close_price, amount, volume, reserved = struct.unpack('IIIIIIII', chunk)
                
                date_str = str(date)
                year = int(date_str[:4])
                month = int(date_str[4:6])
                day = int(date_str[6:8])
                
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
    
    def get_all_stocks(self, market):
        lday_path = os.path.join(self.base_path, market, 'lday')
        if not os.path.exists(lday_path):
            return []
        
        stocks = []
        for file in os.listdir(lday_path):
            if file.endswith('.day'):
                stock_code = file.replace(f'{market}', '').replace('.day', '')
                stocks.append(stock_code)
        
        return sorted(stocks)

def plot_stock_candles(stock_data, stock_name, ax):
    if not stock_data:
        ax.text(0.5, 0.5, f'{stock_name}\n无数据', 
                ha='center', va='center', transform=ax.transAxes)
        ax.set_title(stock_name)
        return
    
    dates = [d['date'] for d in stock_data]
    opens = [d['open'] for d in stock_data]
    highs = [d['high'] for d in stock_data]
    lows = [d['low'] for d in stock_data]
    closes = [d['close'] for d in stock_data]
    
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
    
    ax.set_title(stock_name, fontsize=10)
    ax.grid(True, alpha=0.3)
    ax.tick_params(axis='x', rotation=45, labelsize=8)
    ax.tick_params(axis='y', labelsize=8)

def main():
    base_path = r'D:\zd_zxjtzq_gm\vipdoc'
    reader = TdxDayReader(base_path)
    
    stocks_to_plot = [
        ('sh', '000001'),
        ('sh', '000002'),
        ('sh', '000003'),
        ('sh', '000009'),
        ('sh', '000010'),
        ('sz', '000001'),
        ('sz', '000002'),
        ('sz', '000004'),
        ('sz', '000006'),
        ('sz', '000007')
    ]
    
    fig, axes = plt.subplots(5, 2, figsize=(15, 20))
    axes = axes.flatten()
    
    for idx, (market, code) in enumerate(stocks_to_plot):
        stock_data = reader.read_day_file(market, code)
        
        if stock_data and len(stock_data) > 0:
            stock_name = f'{market.upper()}{code}'
            plot_stock_candles(stock_data[-100:], stock_name, axes[idx])
        else:
            axes[idx].text(0.5, 0.5, f'{market.upper()}{code}\n无数据', 
                          ha='center', va='center', transform=axes[idx].transAxes)
            axes[idx].set_title(f'{market.upper()}{code}')
    
    plt.tight_layout()
    plt.savefig('stock_charts.png', dpi=150, bbox_inches='tight')
    plt.show()
    print('图表已保存为 stock_charts.png')

if __name__ == '__main__':
    main()
