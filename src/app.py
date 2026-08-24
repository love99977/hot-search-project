"""
GUI应用程序（HotSearchApp）
============================
GUI组核心模块，基于Tkinter开发桌面应用，集成所有功能入口。

界面布局：
- 顶部菜单栏：文件、配置、扩展功能、帮助
- 左侧功能区（35%）：热搜榜、关键词查询、前缀补全、趋势分析、系统统计
- 右侧结果区（65%）：结果展示、文本输出
- 底部状态栏：系统状态信息

功能入口：
1. 数据加载（CSV/TXT）
2. 实时热搜榜Top K
3. 关键词热度查询
4. 前缀自动补全
5. 舆情趋势分析
6. 扩展A：共现网络分析
7. 扩展B：热词突发检测
8. 扩展E：词云、趋势图、共现图可视化
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import threading
import time
import os
from datetime import datetime

from src.engine import HotSearchEngine
from src.extensions import Visualizer


class HotSearchApp:
    """实时热搜榜与舆情分析系统GUI应用"""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("实时热搜榜与舆情分析系统 v1.0")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 650)
        self.root.resizable(True, True)

        # 设置主题色
        self.style = ttk.Style()
        try:
            self.style.theme_use('clam')
        except tk.TclError:
            pass

        # 初始化引擎
        self.engine = HotSearchEngine(top_k=10)

        # GUI变量
        self.k_var = tk.StringVar(value="10")
        self.query_var = tk.StringVar()
        self.prefix_var = tk.StringVar()
        self.trend_var = tk.StringVar()
        self.limit_var = tk.StringVar(value="10")
        self.cooccur_var = tk.StringVar()
        self.burst_threshold_var = tk.StringVar(value="2.0")

        # 输出目录
        self.output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")
        os.makedirs(self.output_dir, exist_ok=True)

        # 设置UI
        self._setup_menu()
        self._setup_layout()

        # 状态栏
        self.status_var = tk.StringVar(value="就绪 | 请加载数据文件开始分析")
        status_bar = ttk.Label(root, textvariable=self.status_var,
                               relief=tk.SUNKEN, anchor=tk.W, padding=(10, 3))
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        # 绑定热搜榜双击事件
        self.hot_listbox.bind('<Double-Button-1>', self._on_hot_double_click)

    # ============================================================
    # 菜单栏
    # ============================================================

    def _setup_menu(self):
        """创建菜单栏"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="加载数据文件...", command=self.load_data, accelerator="Ctrl+O")
        file_menu.add_command(label="加载停用词...", command=self.load_stopwords)
        file_menu.add_separator()
        file_menu.add_command(label="重置系统", command=self.reset_engine)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit, accelerator="Ctrl+Q")
        menubar.add_cascade(label="文件", menu=file_menu)

        # 配置菜单
        config_menu = tk.Menu(menubar, tearoff=0)
        config_menu.add_command(label="设置热搜榜 Top K...", command=self.set_topk)
        menubar.add_cascade(label="配置", menu=config_menu)

        # 扩展功能菜单
        ext_menu = tk.Menu(menubar, tearoff=0)
        ext_menu.add_command(label="共现网络分析", command=self.show_cooccur_dialog)
        ext_menu.add_command(label="热词突发检测", command=self.detect_burst)
        ext_menu.add_separator()
        ext_menu.add_command(label="生成词云图", command=self.generate_wordcloud)
        ext_menu.add_command(label="生成趋势图", command=self.generate_trend_chart)
        ext_menu.add_command(label="生成共现网络图", command=self.generate_cooccur_chart)
        menubar.add_cascade(label="扩展功能", menu=ext_menu)

        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="功能说明", command=self.show_help)
        help_menu.add_command(label="关于", command=self.show_about)
        menubar.add_cascade(label="帮助", menu=help_menu)

        # 快捷键绑定
        self.root.bind('<Control-o>', lambda e: self.load_data())
        self.root.bind('<Control-q>', lambda e: self.root.quit())

    # ============================================================
    # 主界面布局
    # ============================================================

    def _setup_layout(self):
        """创建主界面布局"""
        # 主容器：左（功能区） + 右（结果区）
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # ===== 左侧功能区 =====
        left_frame = ttk.Frame(main_frame, width=400)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        left_frame.pack_propagate(False)

        # 使用Canvas + Scrollbar实现左侧可滚动
        canvas = tk.Canvas(left_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(left_frame, orient="vertical", command=canvas.yview)
        scroll_frame = ttk.Frame(canvas)

        scroll_frame.bind("<Configure>",
                          lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw", width=380)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # ---- 1. 实时热搜榜 ----
        hot_frame = ttk.LabelFrame(scroll_frame, text=" 实时热搜榜 Top K ", padding=(10, 5))
        hot_frame.pack(fill=tk.X, pady=(0, 8))

        self.hot_listbox = tk.Listbox(hot_frame, height=10, font=("微软雅黑", 10),
                                      selectbackground='#FF6600', selectforeground='white')
        self.hot_listbox.pack(fill=tk.X, pady=5)

        btn_frame_hot = ttk.Frame(hot_frame)
        btn_frame_hot.pack(fill=tk.X)
        ttk.Button(btn_frame_hot, text="刷新榜单", command=self.refresh_hot).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame_hot, text="查询选中词", command=self._query_selected).pack(side=tk.LEFT, padx=2)

        # ---- 2. 关键词查询 ----
        query_frame = ttk.LabelFrame(scroll_frame, text=" 关键词热度查询 ", padding=(10, 5))
        query_frame.pack(fill=tk.X, pady=(0, 8))

        q_row = ttk.Frame(query_frame)
        q_row.pack(fill=tk.X, pady=2)
        ttk.Label(q_row, text="关键词：").pack(side=tk.LEFT)
        ttk.Entry(q_row, textvariable=self.query_var, width=18).pack(side=tk.LEFT, padx=5)
        ttk.Button(q_row, text="查询", command=self.query_word).pack(side=tk.LEFT)

        # ---- 3. 前缀自动补全 ----
        prefix_frame = ttk.LabelFrame(scroll_frame, text=" 前缀自动补全 ", padding=(10, 5))
        prefix_frame.pack(fill=tk.X, pady=(0, 8))

        p_row1 = ttk.Frame(prefix_frame)
        p_row1.pack(fill=tk.X, pady=2)
        ttk.Label(p_row1, text="前缀：").pack(side=tk.LEFT)
        ttk.Entry(p_row1, textvariable=self.prefix_var, width=14).pack(side=tk.LEFT, padx=5)
        ttk.Button(p_row1, text="补全", command=self.prefix_complete).pack(side=tk.LEFT)

        p_row2 = ttk.Frame(prefix_frame)
        p_row2.pack(fill=tk.X, pady=2)
        ttk.Label(p_row2, text="数量：").pack(side=tk.LEFT)
        ttk.Entry(p_row2, textvariable=self.limit_var, width=5).pack(side=tk.LEFT, padx=5)

        self.prefix_listbox = tk.Listbox(prefix_frame, height=5, font=("微软雅黑", 9))
        self.prefix_listbox.pack(fill=tk.X, pady=5)

        # ---- 4. 趋势分析 ----
        trend_frame = ttk.LabelFrame(scroll_frame, text=" 舆情趋势分析 ", padding=(10, 5))
        trend_frame.pack(fill=tk.X, pady=(0, 8))

        t_row = ttk.Frame(trend_frame)
        t_row.pack(fill=tk.X, pady=2)
        ttk.Label(t_row, text="关键词：").pack(side=tk.LEFT)
        ttk.Entry(t_row, textvariable=self.trend_var, width=14).pack(side=tk.LEFT, padx=5)
        ttk.Button(t_row, text="查看趋势", command=self.show_trend).pack(side=tk.LEFT)
        ttk.Button(t_row, text="生成图表", command=self.generate_trend_chart).pack(side=tk.LEFT, padx=2)

        # ---- 5. 扩展功能快捷入口 ----
        ext_frame = ttk.LabelFrame(scroll_frame, text=" 扩展功能 ", padding=(10, 5))
        ext_frame.pack(fill=tk.X, pady=(0, 8))

        ext_row1 = ttk.Frame(ext_frame)
        ext_row1.pack(fill=tk.X, pady=2)
        ttk.Label(ext_row1, text="共现词：").pack(side=tk.LEFT)
        ttk.Entry(ext_row1, textvariable=self.cooccur_var, width=12).pack(side=tk.LEFT, padx=5)
        ttk.Button(ext_row1, text="分析", command=self.analyze_cooccur).pack(side=tk.LEFT)

        ext_row2 = ttk.Frame(ext_frame)
        ext_row2.pack(fill=tk.X, pady=2)
        ttk.Button(ext_row2, text="热词突发检测", command=self.detect_burst).pack(side=tk.LEFT, padx=2)
        ttk.Button(ext_row2, text="生成词云", command=self.generate_wordcloud).pack(side=tk.LEFT, padx=2)

        # ---- 6. 系统统计 ----
        stats_frame = ttk.LabelFrame(scroll_frame, text=" 系统统计 ", padding=(10, 5))
        stats_frame.pack(fill=tk.X, pady=(0, 8))

        self.stats_text = tk.Text(stats_frame, height=5, font=("微软雅黑", 9),
                                  state=tk.DISABLED, bg='#f5f5f5', relief=tk.FLAT)
        self.stats_text.pack(fill=tk.X, pady=5)

        # ===== 右侧结果区 =====
        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # 结果区标题
        result_header = ttk.Frame(right_frame)
        result_header.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(result_header, text="分析结果", font=("微软雅黑", 11, "bold")).pack(side=tk.LEFT)

        btn_frame = ttk.Frame(result_header)
        btn_frame.pack(side=tk.RIGHT)
        ttk.Button(btn_frame, text="更新统计", command=self.update_stats).pack(side=tk.RIGHT, padx=2)
        ttk.Button(btn_frame, text="清空结果", command=self.clear_result).pack(side=tk.RIGHT, padx=2)

        # 结果文本区
        self.result_text = scrolledtext.ScrolledText(
            right_frame, wrap=tk.WORD, font=("Consolas", 10),
            bg='white', relief=tk.SOLID, borderwidth=1
        )
        self.result_text.pack(fill=tk.BOTH, expand=True)
        self.result_text.config(state=tk.DISABLED)

        # 配置标签样式
        self.result_text.tag_config("info", foreground="#0066CC")
        self.result_text.tag_config("success", foreground="#009933")
        self.result_text.tag_config("error", foreground="#CC0000")
        self.result_text.tag_config("hot", foreground="#FF6600")
        self.result_text.tag_config("header", foreground="#333333", font=("微软雅黑", 11, "bold"))
        self.result_text.tag_config("normal", foreground="#333333")

    # ============================================================
    # 结果显示工具
    # ============================================================

    def display_result(self, message: str, tag: str = "normal"):
        """显示结果到右侧区域"""
        self.result_text.config(state=tk.NORMAL)
        time_str = datetime.now().strftime("[%H:%M:%S] ")
        self.result_text.insert(tk.END, time_str + message + "\n", tag)
        self.result_text.see(tk.END)
        self.result_text.config(state=tk.DISABLED)

    def display_header(self, title: str):
        """显示分隔标题"""
        self.result_text.config(state=tk.NORMAL)
        self.result_text.insert(tk.END, "\n" + "=" * 60 + "\n", "header")
        self.result_text.insert(tk.END, f"  {title}\n", "header")
        self.result_text.insert(tk.END, "=" * 60 + "\n", "header")
        self.result_text.see(tk.END)
        self.result_text.config(state=tk.DISABLED)

    def clear_result(self):
        """清空结果区"""
        self.result_text.config(state=tk.NORMAL)
        self.result_text.delete(1.0, tk.END)
        self.result_text.config(state=tk.DISABLED)

    # ============================================================
    # 功能1：数据加载
    # ============================================================

    def load_data(self):
        """加载数据文件"""
        filepath = filedialog.askopenfilename(
            title="选择数据文件",
            filetypes=[("CSV文件", "*.csv"), ("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        if not filepath:
            return

        self.status_var.set("正在加载数据，请稍候...")
        self.display_result(f"开始加载数据：{os.path.basename(filepath)}", "info")

        # 在子线程中加载，避免阻塞GUI
        def load_thread():
            success = self.engine.load_data(filepath)
            self.root.after(0, lambda: self._on_load_finish(success))

        threading.Thread(target=load_thread, daemon=True).start()

    def _on_load_finish(self, success):
        """数据加载完成回调"""
        if success:
            stats = self.engine.get_stats()
            self.display_result(
                f"数据加载成功！共 {stats['total_texts']} 条文本，"
                f"{stats['unique_words']} 个不同关键词",
                "success"
            )
            self.refresh_hot()
            self.update_stats()
            self.status_var.set(f"就绪 | 已加载 {stats['total_texts']} 条文本，{stats['unique_words']} 个关键词")
        else:
            self.display_result("数据加载失败，请检查文件格式和编码", "error")
            self.status_var.set("就绪 | 加载失败")

    def load_stopwords(self):
        """加载停用词文件"""
        filepath = filedialog.askopenfilename(
            title="选择停用词文件",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        if filepath:
            if self.engine.load_stopwords_from_file(filepath):
                self.display_result(f"停用词加载成功：{os.path.basename(filepath)}", "success")
            else:
                self.display_result("停用词加载失败", "error")

    def reset_engine(self):
        """重置系统"""
        if messagebox.askyesno("确认", "确定要重置系统吗？所有已加载数据将被清空。"):
            self.engine.reset()
            self.hot_listbox.delete(0, tk.END)
            self.prefix_listbox.delete(0, tk.END)
            self.clear_result()
            self.update_stats()
            self.status_var.set("就绪 | 系统已重置")
            self.display_result("系统已重置", "info")

    # ============================================================
    # 功能2/3：热搜榜
    # ============================================================

    def refresh_hot(self):
        """刷新热搜榜"""
        topk = self.engine.get_topk()
        self.hot_listbox.delete(0, tk.END)

        if not topk:
            self.hot_listbox.insert(tk.END, "  暂无数据，请先加载数据")
            return

        medals = [" 1.", " 2.", " 3."]
        for i, (word, freq) in enumerate(topk):
            prefix = medals[i] if i < 3 else f" {i+1}."
            display = f"{prefix}  {word}    热度: {freq}"
            self.hot_listbox.insert(tk.END, display)

        self.display_result(f"热搜榜已刷新，共 {len(topk)} 个关键词", "info")

    def _on_hot_double_click(self, event):
        """双击热搜榜条目快速查询"""
        self._query_selected()

    def _query_selected(self):
        """查询热搜榜中选中的词"""
        selection = self.hot_listbox.curselection()
        if selection:
            text = self.hot_listbox.get(selection[0])
            # 从显示文本中提取关键词
            parts = text.strip().split()
            if len(parts) >= 2:
                word = parts[1]
                self.query_var.set(word)
                self.query_word()

    # ============================================================
    # 功能4：关键词查询
    # ============================================================

    def query_word(self):
        """查询关键词热度"""
        word = self.query_var.get().strip()
        if not word:
            self.display_result("请输入关键词", "error")
            return

        result = self.engine.query_word(word)
        if not result['exists']:
            self.display_result(f"关键词「{word}」不存在于当前数据中", "info")
            return

        self.display_header(f"关键词查询：{word}")

        msg = f"  热度（出现次数）：{result['freq']}\n"
        msg += f"  关联文本样例（最多5条）：\n"
        for i, (ts, src, content) in enumerate(result['samples'], 1):
            time_str = datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M')
            short = content[:80] + ('...' if len(content) > 80 else '')
            msg += f"    [{i}] ({time_str} / {src}) {short}\n"

        self.display_result(msg, "hot")

    # ============================================================
    # 功能5：前缀补全
    # ============================================================

    def prefix_complete(self):
        """前缀自动补全"""
        prefix = self.prefix_var.get().strip()
        if not prefix:
            self.display_result("请输入前缀", "error")
            return

        try:
            limit = int(self.limit_var.get())
        except ValueError:
            limit = 10

        results = self.engine.prefix_search(prefix, limit)
        self.prefix_listbox.delete(0, tk.END)

        if not results:
            self.prefix_listbox.insert(tk.END, "  无匹配结果")
            self.display_result(f"无关键词以「{prefix}」开头", "info")
            return

        for word, freq in results:
            self.prefix_listbox.insert(tk.END, f"  {word}  (热度: {freq})")

        self.display_result(f"找到 {len(results)} 个以「{prefix}」开头的关键词", "success")

    # ============================================================
    # 功能6：趋势分析
    # ============================================================

    def show_trend(self):
        """显示趋势分析（文本形式）"""
        word = self.trend_var.get().strip()
        if not word:
            self.display_result("请输入关键词", "error")
            return

        trend_data = self.engine.get_trend_with_time(word)
        if not trend_data:
            self.display_result(f"关键词「{word}」无趋势数据", "info")
            return

        self.display_header(f"舆情趋势：{word}")

        msg = f"  共 {len(trend_data)} 个时间窗口\n\n"
        max_count = max(c for _, c in trend_data)
        for time_str, count in trend_data:
            # 文本柱状图
            bar_len = int(count / max_count * 30) if max_count > 0 else 0
            bar = '█' * bar_len
            msg += f"  {time_str}  {count:4d}  {bar}\n"

        self.display_result(msg, "info")

    # ============================================================
    # 扩展功能A：共现网络分析
    # ============================================================

    def analyze_cooccur(self):
        """共现网络分析"""
        word = self.cooccur_var.get().strip()
        if not word:
            self.display_result("请输入要分析的关键词", "error")
            return

        results = self.engine.get_co_occur(word, top_n=15)
        if not results:
            self.display_result(f"关键词「{word}」无共现数据", "info")
            return

        self.display_header(f"共现网络分析：{word}")

        msg = f"  与「{word}」共现最频繁的关键词：\n\n"
        max_count = results[0][1] if results else 1
        for i, (related, count) in enumerate(results, 1):
            bar_len = int(count / max_count * 25)
            bar = '█' * bar_len
            msg += f"  {i:2d}. {related:12s}  共现 {count:4d} 次  {bar}\n"

        self.display_result(msg, "hot")

    def show_cooccur_dialog(self):
        """共现网络分析对话框"""
        dialog = tk.Toplevel(self.root)
        dialog.title("共现网络分析")
        dialog.geometry("400x200")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text="输入关键词：").pack(pady=10)
        entry = ttk.Entry(dialog, width=20)
        entry.pack(pady=5)
        entry.insert(0, self.cooccur_var.get())

        def confirm():
            word = entry.get().strip()
            if word:
                self.cooccur_var.set(word)
                self.analyze_cooccur()
            dialog.destroy()

        ttk.Button(dialog, text="分析", command=confirm).pack(pady=10)

    # ============================================================
    # 扩展功能B：热词突发检测
    # ============================================================

    def detect_burst(self):
        """热词突发检测"""
        try:
            threshold = float(self.burst_threshold_var.get())
        except ValueError:
            threshold = 2.0

        self.status_var.set("正在进行突发检测...")

        def detect_thread():
            results = self.engine.detect_burst(threshold=threshold, min_freq=3)
            self.root.after(0, lambda: self._on_burst_finish(results))

        threading.Thread(target=detect_thread, daemon=True).start()

    def _on_burst_finish(self, results):
        """突发检测完成回调"""
        self.display_header("热词突发检测")

        if not results:
            self.display_result("  未检测到突发热词（当前窗口数据可能不足）", "info")
            self.status_var.set("就绪 | 突发检测完成")
            return

        msg = f"  共检测到 {len(results)} 个突发热词：\n\n"
        for i, (word, ratio) in enumerate(results, 1):
            msg += f"  {i:2d}. {word:15s}  突增倍数: {ratio:.2f}x\n"

        self.display_result(msg, "hot")
        self.status_var.set(f"就绪 | 检测到 {len(results)} 个突发热词")

    # ============================================================
    # 扩展功能E：可视化
    # ============================================================

    def generate_wordcloud(self):
        """生成词云图"""
        if self.engine.word_count.size == 0:
            self.display_result("请先加载数据", "error")
            return

        self.status_var.set("正在生成词云图...")

        def wc_thread():
            # 构建频率字典
            freq_dict = {}
            for word in self.engine.word_count.keys():
                freq = self.engine.word_count.get(word)
                if freq > 0:
                    freq_dict[word] = freq

            save_path = os.path.join(self.output_dir, "wordcloud.png")
            result = Visualizer.generate_wordcloud(freq_dict, save_path)
            self.root.after(0, lambda: self._on_chart_finish(result, "词云图"))

        threading.Thread(target=wc_thread, daemon=True).start()

    def generate_trend_chart(self):
        """生成趋势折线图"""
        word = self.trend_var.get().strip()
        if not word:
            self.display_result("请先在趋势分析中输入关键词", "error")
            return

        trend_data = self.engine.get_trend_with_time(word)
        if not trend_data:
            self.display_result(f"关键词「{word}」无趋势数据", "info")
            return

        self.status_var.set("正在生成趋势图...")

        def chart_thread():
            save_path = os.path.join(self.output_dir, f"trend_{word}.png")
            result = Visualizer.plot_trend(trend_data, word, save_path)
            self.root.after(0, lambda: self._on_chart_finish(result, "趋势图"))

        threading.Thread(target=chart_thread, daemon=True).start()

    def generate_cooccur_chart(self):
        """生成共现网络图"""
        if self.engine.word_count.size == 0:
            self.display_result("请先加载数据", "error")
            return

        self.status_var.set("正在生成共现网络图...")

        def chart_thread():
            graph_data = self.engine.get_co_occur_graph(top_words=20, top_edges=50)
            save_path = os.path.join(self.output_dir, "cooccur_graph.png")
            result = Visualizer.plot_co_occur_graph(graph_data, save_path)
            self.root.after(0, lambda: self._on_chart_finish(result, "共现网络图"))

        threading.Thread(target=chart_thread, daemon=True).start()

    def _on_chart_finish(self, result, chart_name):
        """图表生成完成回调"""
        if result:
            self.display_result(f"{chart_name}已生成：{result}", "success")
            messagebox.showinfo("生成成功", f"{chart_name}已保存至：\n{result}")
        else:
            self.display_result(
                f"{chart_name}生成失败，请确认已安装 matplotlib 和 wordcloud 库\n"
                f"安装命令：pip install matplotlib wordcloud",
                "error"
            )
        self.status_var.set("就绪")

    # ============================================================
    # 系统统计
    # ============================================================

    def update_stats(self):
        """更新统计信息"""
        stats = self.engine.get_stats()
        self.stats_text.config(state=tk.NORMAL)
        self.stats_text.delete(1.0, tk.END)
        self.stats_text.insert(tk.END,
            f"  总文本数：{stats['total_texts']}\n"
            f"  总词数：  {stats['total_words']}\n"
            f"  不同关键词：{stats['unique_words']}\n"
            f"  热搜榜容量：Top {stats['top_k']}\n"
            f"  堆中元素：{stats['heap_size']}"
        )
        self.stats_text.config(state=tk.DISABLED)

    # ============================================================
    # 配置
    # ============================================================

    def set_topk(self):
        """设置Top K值"""
        dialog = tk.Toplevel(self.root)
        dialog.title("设置热搜榜 Top K")
        dialog.geometry("280x150")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text="热搜榜容量 K：", font=("微软雅黑", 10)).pack(pady=15)
        k_entry = ttk.Entry(dialog, textvariable=self.k_var, width=10, font=("微软雅黑", 12))
        k_entry.pack(pady=5)
        k_entry.focus_set()

        def confirm():
            try:
                k = int(self.k_var.get())
                if k < 1:
                    raise ValueError
                self.engine.top_k = k
                self.engine.heap = MinHeap(max_size=k)
                # 重新构建堆
                for word in self.engine.word_count.keys():
                    freq = self.engine.word_count.get(word)
                    self.engine.heap.push(freq, word)
                self.display_result(f"Top K 已更新为 {k}", "success")
                self.refresh_hot()
                self.update_stats()
                dialog.destroy()
            except ValueError:
                messagebox.showerror("错误", "请输入正整数")

        ttk.Button(dialog, text="确认", command=confirm).pack(pady=10)

    # ============================================================
    # 帮助
    # ============================================================

    def show_help(self):
        """显示功能说明"""
        help_text = """实时热搜榜与舆情分析系统 - 功能说明

【基础功能】
1. 数据加载：支持CSV格式（timestamp, source, content）
2. 实时热搜榜：显示当前热度最高的K个关键词
3. 关键词查询：查询任意关键词的出现次数及关联文本
4. 前缀补全：输入前缀，自动匹配关键词列表（按热度排序）
5. 趋势分析：查看关键词热度随时间变化（文本柱状图）

【扩展功能】
A. 共现网络分析：查询与指定词共现最频繁的相关词
B. 热词突发检测：检测短时间内词频突增的关键词
E. 可视化增强：词云图、趋势折线图、共现网络图

【操作提示】
- 首次使用请先通过「文件 -> 加载数据文件」加载CSV数据
- 双击热搜榜条目可快速查询该词
- 停用词可自定义加载（txt格式，每行一个词）
- 图表生成需要 matplotlib 和 wordcloud 库
  安装：pip install matplotlib wordcloud

【核心数据结构（自主实现）】
- HashTable：链地址法哈希表，词频统计
- MinHeap：小顶堆，Top K动态维护
- Trie：字典树，前缀自动补全
"""
        messagebox.showinfo("功能说明", help_text)

    def show_about(self):
        """显示关于信息"""
        about_text = """实时热搜榜与舆情分析系统 v1.0

《数据结构》课程设计项目

核心技术：
- Python 3 + Tkinter
- 自主实现：哈希表（链地址法）、小顶堆、字典树
- 算法：Top K维护、前缀匹配、时间序列聚合、共现分析、突发检测

扩展功能：共现网络(A) + 热词突发检测(B) + 可视化增强(E)

开发团队：数据结构课程设计小组
开发日期：2026年8月
"""
        messagebox.showinfo("关于", about_text)


def main():
    """应用入口"""
    try:
        root = tk.Tk()
        app = HotSearchApp(root)
        root.mainloop()
    except Exception as e:
        import traceback
        traceback.print_exc()
        try:
            messagebox.showerror("启动失败", f"应用启动时发生异常：\n{str(e)}")
        except Exception:
            print(f"启动失败：{e}")


if __name__ == "__main__":
    main()
