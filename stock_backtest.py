import tkinter as tk
from tkinter import ttk, scrolledtext
import os
import struct
import datetime
import threading
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

class StockBacktester:
    def __init__(self, root):
        self.root = root
        self.root.title("股票回测分析工具")
        self.root.geometry("1400x900")
        
        self.base_path = r'D:\zd_zxjtzq_gm\vipdoc'
        self.current_stock_data = []
        self.current_results = []
        self.selected_period = None
        
        self.setup_ui()
    
    def setup_ui(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        left_frame = ttk.Frame(main_frame)
        left_frame.grid(row=0, column=0, rowspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 10))
        
        right_frame = ttk.Frame(main_frame)
        right_frame.grid(row=0, column=1, rowspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.setup_input_panel(left_frame)
        self.setup_result_panel(right_frame)
    
    def setup_input_panel(self, parent):
        input_frame = ttk.LabelFrame(parent, text="股票代码输入", padding="10")
        input_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(input_frame, text="股票代码:").pack(anchor=tk.W)
        
        code_frame = ttk.Frame(input_frame)
        code_frame.pack(fill=tk.X, pady=5)
        
        self.stock_code_var = tk.StringVar()
        self.stock_code_entry = ttk.Entry(code_frame, textvariable=self.stock_code_var)
        self.stock_code_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.market_var = tk.StringVar(value="sh")
        market_combo = ttk.Combobox(code_frame, textvariable=self.market_var, values=["sh", "sz"], width=5)
        market_combo.pack(side=tk.LEFT, padx=5)
        
        load_button = ttk.Button(input_frame, text="加载数据", command=self.load_stock_data)
        load_button.pack(fill=tk.X, pady=5)
        
        ttk.Separator(input_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        ttk.Label(input_frame, text="回测功能:").pack(anchor=tk.W)
        
        button_frame = ttk.Frame(input_frame)
        button_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(button_frame, text="计算20%涨幅次数", 
                  command=lambda: self.calculate_rise(0.20)).pack(fill=tk.X, pady=2)
        
        ttk.Button(button_frame, text="计算30%涨幅次数", 
                  command=lambda: self.calculate_rise(0.30)).pack(fill=tk.X, pady=2)
        
        info_frame = ttk.LabelFrame(parent, text="数据信息", padding="10")
        info_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.data_info_label = ttk.Label(info_frame, text="未加载数据")
        self.data_info_label.pack(anchor=tk.W)
        
        self.stock_name_label = ttk.Label(info_frame, text="")
        self.stock_name_label.pack(anchor=tk.W)
    
    def setup_result_panel(self, parent):
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)
        parent.rowconfigure(1, weight=1)
        
        top_frame = ttk.Frame(parent)
        top_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        bottom_frame = ttk.Frame(parent)
        bottom_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.setup_text_panel(top_frame)
        self.setup_chart_panel(bottom_frame)
    
    def setup_text_panel(self, parent):
        text_frame = ttk.LabelFrame(parent, text="回测结果", padding="10")
        text_frame.pack(fill=tk.BOTH, expand=True)
        
        self.result_text = scrolledtext.ScrolledText(text_frame, wrap=tk.WORD, height=15)
        self.result_text.pack(fill=tk.BOTH, expand=True)
        
        self.result_text.insert(tk.END, "请先加载股票数据，然后选择回测功能")
        self.result_text.config(state=tk.DISABLED)
        
        ttk.Separator(text_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        select_frame = ttk.Frame(text_frame)
        select_frame.pack(fill=tk.X)
        
        ttk.Label(select_frame, text="选择时间段:").pack(side=tk.LEFT)
        
        self.period_var = tk.StringVar()
        self.period_combo = ttk.Combobox(select_frame, textvariable=self.period_var, state="readonly", width=40)
        self.period_combo.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        ttk.Button(select_frame, text="生成K线图", command=self.generate_chart).pack(side=tk.LEFT)
    
    def setup_chart_panel(self, parent):
        chart_frame = ttk.LabelFrame(parent, text="K线图显示", padding="10")
        chart_frame.pack(fill=tk.BOTH, expand=True)
        
        self.figure = plt.Figure(figsize=(10, 5), dpi=100)
        self.ax = self.figure.add_subplot(111)
        self.ax.text(0.5, 0.5, '请选择时间段并点击"生成K线图"按钮', 
                     ha='center', va='center', transform=self.ax.transAxes, fontsize=14)
        
        self.canvas = FigureCanvasTkAgg(self.figure, chart_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def load_stock_data(self):
        stock_code = self.stock_code_var.get().strip()
        market = self.market_var.get()
        
        if not stock_code:
            self.show_error("请输入股票代码")
            return
        
        def load_in_background():
            try:
                self.current_stock_data = self.read_day_file(market, stock_code)
                
                if not self.current_stock_data:
                    self.root.after(0, lambda: self.show_error(f"未找到股票 {market.upper()}{stock_code} 的数据"))
                    return
                
                self.root.after(0, lambda: self.update_data_info(market, stock_code))
                
            except Exception as e:
                self.root.after(0, lambda: self.show_error(f"加载数据失败: {str(e)}"))
        
        thread = threading.Thread(target=load_in_background)
        thread.daemon = True
        thread.start()
    
    def read_day_file(self, market, stock_code):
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
    
    def update_data_info(self, market, stock_code):
        if self.current_stock_data:
            total_days = len(self.current_stock_data)
            start_date = self.current_stock_data[0]['date'].strftime('%Y-%m-%d')
            end_date = self.current_stock_data[-1]['date'].strftime('%Y-%m-%d')
            
            self.data_info_label.config(text=f"股票代码: {market.upper()}{stock_code}\n交易日数: {total_days} 天\n上市日期: {start_date}\n最新日期: {end_date}")
            
            stock_name = self.get_stock_name(market, stock_code)
            self.stock_name_label.config(text=f"股票名称: {stock_name}")
    
    def get_stock_name(self, market, stock_code):
        try:
            from stock_names import STOCK_NAMES
            key = f'{market}{stock_code}'
            return STOCK_NAMES.get(key, '未知')
        except:
            return '未知'
    
    def calculate_rise(self, threshold):
        if not self.current_stock_data:
            self.show_error("请先加载股票数据")
            return
        
        def calculate_in_background():
            try:
                results = []
                window_size = 20
                
                for i in range(len(self.current_stock_data) - window_size + 1):
                    start_data = self.current_stock_data[i]
                    end_data = self.current_stock_data[i + window_size - 1]
                    
                    start_close = start_data['close']
                    end_close = end_data['close']
                    
                    if start_close > 0:
                        rise_percent = (end_close - start_close) / start_close
                        
                        if rise_percent >= threshold:
                            start_date = start_data['date'].strftime('%Y年%m月%d日')
                            end_date = end_data['date'].strftime('%Y年%m月%d日')
                            actual_rise = rise_percent * 100
                            
                            results.append({
                                'start_date': start_date,
                                'end_date': end_date,
                                'rise_percent': actual_rise,
                                'start_price': start_close,
                                'end_price': end_close,
                                'start_index': i,
                                'end_index': i + window_size - 1
                            })
                
                self.current_results = results
                self.root.after(0, lambda: self.display_results(results, threshold))
                
            except Exception as e:
                self.root.after(0, lambda: self.show_error(f"计算失败: {str(e)}"))
        
        thread = threading.Thread(target=calculate_in_background)
        thread.daemon = True
        thread.start()
    
    def display_results(self, results, threshold):
        self.result_text.config(state=tk.NORMAL)
        self.result_text.delete(1.0, tk.END)
        
        threshold_percent = int(threshold * 100)
        
        header = f"回测结果 - {threshold_percent}%涨幅分析\n"
        header += f"=" * 50 + "\n\n"
        
        if results:
            count = len(results)
            header += f"满足条件次数: {count} 次\n"
            header += f"时间窗口: 20个交易日\n"
            header += f"涨幅要求: ≥ {threshold_percent}%\n\n"
            header += f"详细记录:\n"
            header += "-" * 50 + "\n"
            
            for i, result in enumerate(results, 1):
                header += f"{i}. {result['start_date']} 到 {result['end_date']}\n"
                header += f"   起始价格: {result['start_price']:.2f} → 结束价格: {result['end_price']:.2f}\n"
                header += f"   涨幅: {result['rise_percent']:.2f}%\n\n"
            
            period_options = [f"{i+1}. {r['start_date']} 到 {r['end_date']}" for i, r in enumerate(results)]
            self.period_combo['values'] = period_options
            if period_options:
                self.period_combo.current(0)
        else:
            header += f"未找到满足{threshold_percent}%涨幅的20日周期\n"
            header += f"可能原因:\n"
            header += f"- 股票在20个交易日内未达到{threshold_percent}%的涨幅\n"
            header += f"- 数据时间范围较短\n"
            self.period_combo['values'] = []
        
        self.result_text.insert(tk.END, header)
        self.result_text.config(state=tk.DISABLED)
    
    def generate_chart(self):
        if not self.current_results:
            self.show_error("请先进行回测计算")
            return
        
        selected = self.period_var.get()
        if not selected:
            self.show_error("请选择时间段")
            return
        
        try:
            index = int(selected.split('.')[0]) - 1
            if 0 <= index < len(self.current_results):
                result = self.current_results[index]
                start_index = result['start_index']
                end_index = result['end_index']
                
                chart_data = self.current_stock_data[start_index:end_index + 1]
                self.plot_candlestick(chart_data, result['start_date'], result['end_date'])
        except Exception as e:
            self.show_error(f"生成图表失败: {str(e)}")
    
    def plot_candlestick(self, stock_data, start_date, end_date):
        self.ax.clear()
        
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
            
            self.ax.bar(dates[i], height, width, bottom=lower, color=color, edgecolor=color)
            self.ax.plot([dates[i], dates[i]], [lows[i], highs[i]], color=color, linewidth=1)
        
        self.ax.set_title(f'K线图 ({start_date} 到 {end_date})', fontsize=14)
        self.ax.grid(True, alpha=0.3)
        self.ax.tick_params(axis='x', rotation=45)
        
        self.figure.tight_layout()
        self.canvas.draw()
    
    def show_error(self, message):
        self.result_text.config(state=tk.NORMAL)
        self.result_text.delete(1.0, tk.END)
        self.result_text.insert(tk.END, f"错误: {message}")
        self.result_text.config(state=tk.DISABLED)

def main():
    root = tk.Tk()
    app = StockBacktester(root)
    root.mainloop()

if __name__ == '__main__':
    main()
