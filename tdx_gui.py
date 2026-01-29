import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import os
import struct
import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import threading

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

class TdxStockViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("通达信股票数据查看器")
        self.root.geometry("1200x800")
        
        self.base_path = r'D:\zd_zxjtzq_gm\vipdoc'
        self.sh_path = os.path.join(self.base_path, 'sh', 'lday')
        self.sz_path = os.path.join(self.base_path, 'sz', 'lday')
        
        self.sh_stocks = []
        self.sz_stocks = []
        self.data_loaded = False
        
        self.setup_ui()
        self.load_data_in_background()
    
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
        
        self.setup_data_info_panel(left_frame)
        self.setup_search_panel(left_frame)
        self.setup_stock_list_panel(left_frame)
        self.setup_chart_panel(right_frame)
    
    def setup_data_info_panel(self, parent):
        info_frame = ttk.LabelFrame(parent, text="数据信息", padding="10")
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.status_label = ttk.Label(info_frame, text="数据加载中...", foreground="orange")
        self.status_label.pack(anchor=tk.W)
        
        self.sh_count_label = ttk.Label(info_frame, text="上海股票: 0 只")
        self.sh_count_label.pack(anchor=tk.W)
        
        self.sz_count_label = ttk.Label(info_frame, text="深圳股票: 0 只")
        self.sz_count_label.pack(anchor=tk.W)
        
        self.total_count_label = ttk.Label(info_frame, text="总计: 0 只")
        self.total_count_label.pack(anchor=tk.W)
        
        ttk.Separator(info_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=5)
        
        ttk.Label(info_frame, text="数据路径:").pack(anchor=tk.W)
        ttk.Label(info_frame, text=self.sh_path, font=('Arial', 8)).pack(anchor=tk.W)
        ttk.Label(info_frame, text=self.sz_path, font=('Arial', 8)).pack(anchor=tk.W)
    
    def setup_search_panel(self, parent):
        search_frame = ttk.LabelFrame(parent, text="股票查询", padding="10")
        search_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(search_frame, text="股票代码:").pack(anchor=tk.W)
        
        input_frame = ttk.Frame(search_frame)
        input_frame.pack(fill=tk.X, pady=5)
        
        self.stock_code_var = tk.StringVar()
        self.stock_code_entry = ttk.Entry(input_frame, textvariable=self.stock_code_var)
        self.stock_code_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.market_var = tk.StringVar(value="sh")
        market_combo = ttk.Combobox(input_frame, textvariable=self.market_var, values=["sh", "sz"], width=5)
        market_combo.pack(side=tk.LEFT, padx=5)
        
        view_button = ttk.Button(search_frame, text="查看K线图", command=self.view_stock_chart)
        view_button.pack(fill=tk.X, pady=5)
        
        quick_view_frame = ttk.Frame(search_frame)
        quick_view_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(quick_view_frame, text="上证指数", command=lambda: self.quick_view('sh', '000001')).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
        ttk.Button(quick_view_frame, text="平安银行", command=lambda: self.quick_view('sz', '000001')).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
    
    def setup_stock_list_panel(self, parent):
        list_frame = ttk.LabelFrame(parent, text="股票列表", padding="10")
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        search_frame = ttk.Frame(list_frame)
        search_frame.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(search_frame, text="搜索:").pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        search_entry.bind('<KeyRelease>', self.filter_stock_list)
        
        self.stock_listbox = tk.Listbox(list_frame, height=20)
        self.stock_listbox.pack(fill=tk.BOTH, expand=True)
        self.stock_listbox.bind('<Double-Button-1>', self.on_stock_double_click)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.stock_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.stock_listbox.config(yscrollcommand=scrollbar.set)
    
    def setup_chart_panel(self, parent):
        chart_frame = ttk.LabelFrame(parent, text="K线图", padding="10")
        chart_frame.pack(fill=tk.BOTH, expand=True)
        
        self.figure = plt.Figure(figsize=(8, 6), dpi=100)
        self.ax = self.figure.add_subplot(111)
        self.ax.text(0.5, 0.5, '请选择股票查看K线图', 
                     ha='center', va='center', transform=self.ax.transAxes, fontsize=14)
        
        self.canvas = FigureCanvasTkAgg(self.figure, chart_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def load_data_in_background(self):
        def load_data():
            try:
                self.sh_stocks = self.load_stock_list(self.sh_path, 'sh')
                self.sz_stocks = self.load_stock_list(self.sz_path, 'sz')
                self.data_loaded = True
                
                self.root.after(0, self.update_data_info)
                self.root.after(0, self.populate_stock_list)
            except Exception as e:
                self.root.after(0, lambda: self.show_error(f"数据加载失败: {str(e)}"))
        
        thread = threading.Thread(target=load_data)
        thread.daemon = True
        thread.start()
    
    def load_stock_list(self, path, market):
        stocks = []
        if not os.path.exists(path):
            return stocks
        
        for file in os.listdir(path):
            if file.endswith('.day'):
                stock_code = file.replace(f'{market}', '').replace('.day', '')
                stocks.append(stock_code)
        
        return sorted(stocks)
    
    def update_data_info(self):
        if self.data_loaded:
            self.status_label.config(text="数据加载完成", foreground="green")
            self.sh_count_label.config(text=f"上海股票: {len(self.sh_stocks)} 只")
            self.sz_count_label.config(text=f"深圳股票: {len(self.sz_stocks)} 只")
            self.total_count_label.config(text=f"总计: {len(self.sh_stocks) + len(self.sz_stocks)} 只")
        else:
            self.status_label.config(text="数据加载失败", foreground="red")
    
    def populate_stock_list(self):
        self.stock_listbox.delete(0, tk.END)
        
        for stock in self.sh_stocks:
            self.stock_listbox.insert(tk.END, f"sh{stock}")
        
        for stock in self.sz_stocks:
            self.stock_listbox.insert(tk.END, f"sz{stock}")
    
    def filter_stock_list(self, event=None):
        search_text = self.search_var.get().lower()
        
        self.stock_listbox.delete(0, tk.END)
        
        for stock in self.sh_stocks:
            if search_text in stock.lower():
                self.stock_listbox.insert(tk.END, f"sh{stock}")
        
        for stock in self.sz_stocks:
            if search_text in stock.lower():
                self.stock_listbox.insert(tk.END, f"sz{stock}")
    
    def on_stock_double_click(self, event):
        selection = self.stock_listbox.curselection()
        if selection:
            stock_full_code = self.stock_listbox.get(selection[0])
            market = stock_full_code[:2]
            stock_code = stock_full_code[2:]
            self.view_stock_chart_with_code(market, stock_code)
    
    def quick_view(self, market, stock_code):
        self.market_var.set(market)
        self.stock_code_var.set(stock_code)
        self.view_stock_chart()
    
    def view_stock_chart(self):
        stock_code = self.stock_code_var.get().strip()
        market = self.market_var.get()
        
        if not stock_code:
            messagebox.showwarning("警告", "请输入股票代码")
            return
        
        self.view_stock_chart_with_code(market, stock_code)
    
    def view_stock_chart_with_code(self, market, stock_code):
        try:
            stock_data = self.read_day_file(market, stock_code)
            
            if not stock_data:
                self.ax.clear()
                self.ax.text(0.5, 0.5, f'{market.upper()}{stock_code}\n无数据', 
                             ha='center', va='center', transform=self.ax.transAxes, fontsize=14)
                self.canvas.draw()
                return
            
            self.plot_candlestick(stock_data, f'{market.upper()}{stock_code}')
            
        except Exception as e:
            self.show_error(f"查看股票失败: {str(e)}")
    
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
    
    def plot_candlestick(self, stock_data, stock_name):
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
        
        self.ax.set_title(f'{stock_name} 日线图', fontsize=14)
        self.ax.grid(True, alpha=0.3)
        self.ax.tick_params(axis='x', rotation=45)
        
        self.figure.tight_layout()
        self.canvas.draw()
    
    def show_error(self, message):
        messagebox.showerror("错误", message)

def main():
    root = tk.Tk()
    app = TdxStockViewer(root)
    root.mainloop()

if __name__ == '__main__':
    main()
