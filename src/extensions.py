"""
扩展功能模块
=============
包含课程设计扩展功能的实现：

C. Count-Min Sketch：概率统计替代哈希表，降低内存
E. 可视化增强：词云生成、趋势图绘制

注意：词云和趋势图需要 matplotlib 和 wordcloud 库，
若未安装则提供降级方案（文本形式展示）。
"""

import random
from typing import List, Tuple, Dict, Optional


# ============================================================
# 扩展功能C：Count-Min Sketch 近似计数
# ============================================================

class CountMinSketch:
    """
    Count-Min Sketch 近似计数数据结构

    原理：
    - 使用 d 个哈希函数和一个 d x w 的二维数组
    - 插入时：每个哈希函数计算位置，对应位置 +delta
    - 查询时：取 d 个位置的最小值作为估计值（保证不会低估）
    - 牺牲少量精度，换取数十倍的内存压缩

    适用场景：亿级关键词的实时统计，内存受限环境
    """

    def __init__(self, width: int = 1000, depth: int = 5):
        """
        初始化Count-Min Sketch

        Args:
            width: 每个哈希函数对应的数组宽度（越大精度越高）
            depth: 哈希函数数量（越多精度越高）
        """
        self.width = width
        self.depth = depth
        # 二维计数表
        self.table = [[0] * width for _ in range(depth)]
        # 每个哈希函数的随机种子
        self._hash_seeds = [random.randint(1, 100000) for _ in range(depth)]

    def _hash(self, key: str, seed: int) -> int:
        """
        带种子的哈希函数

        Args:
            key: 关键词
            seed: 随机种子

        Returns:
            数组索引
        """
        return abs(hash(key + str(seed))) % self.width

    def add(self, key: str, delta: int = 1):
        """
        添加一个元素的计数

        Args:
            key: 关键词
            delta: 增量（默认1）
        """
        for d in range(self.depth):
            idx = self._hash(key, self._hash_seeds[d])
            self.table[d][idx] += delta

    def estimate(self, key: str) -> int:
        """
        估计元素的频率（取所有哈希函数对应位置的最小值）

        由于哈希冲突只会导致高估，取最小值可以最大程度减少高估，
        且保证不会低估真实频率。

        Args:
            key: 关键词

        Returns:
            估计频率
        """
        min_val = float('inf')
        for d in range(self.depth):
            idx = self._hash(key, self._hash_seeds[d])
            min_val = min(min_val, self.table[d][idx])
        return min_val

    def memory_usage(self) -> int:
        """
        返回内存使用量（整数个数）

        Returns:
            整数个数 = width * depth
        """
        return self.width * self.depth


# ============================================================
# 扩展功能E：可视化工具
# ============================================================

class Visualizer:
    """
    可视化工具类

    提供：
    - 词云生成（需要 wordcloud 库）
    - 趋势折线图（需要 matplotlib 库）
    - 共现网络图（需要 matplotlib 库和 networkx，或降级为文本）

    若依赖库未安装，自动降级为文本形式输出。
    """

    @staticmethod
    def check_matplotlib() -> bool:
        """检查matplotlib是否可用"""
        try:
            import matplotlib
            return True
        except ImportError:
            return False

    @staticmethod
    def check_wordcloud() -> bool:
        """检查wordcloud是否可用"""
        try:
            import wordcloud
            return True
        except ImportError:
            return False

    @staticmethod
    def generate_wordcloud(freq_dict: Dict[str, int], save_path: str = "wordcloud.png",
                           width: int = 800, height: int = 600) -> Optional[str]:
        """
        生成词云图

        Args:
            freq_dict: {词: 频率} 字典
            save_path: 保存路径
            width: 图片宽度
            height: 图片高度

        Returns:
            保存路径，失败返回None
        """
        try:
            from wordcloud import WordCloud
            import matplotlib.pyplot as plt

            # 尝试查找中文字体
            font_path = Visualizer._find_chinese_font()

            wc = WordCloud(
                font_path=font_path,
                width=width,
                height=height,
                background_color='white',
                max_words=100,
                colormap='viridis'
            ).generate_from_frequencies(freq_dict)

            plt.figure(figsize=(10, 8))
            plt.imshow(wc, interpolation='bilinear')
            plt.axis('off')
            plt.tight_layout(pad=0)
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            plt.close()
            return save_path
        except ImportError:
            print("警告：wordcloud或matplotlib未安装，无法生成词云图")
            return None
        except Exception as e:
            print(f"生成词云失败：{e}")
            return None

    @staticmethod
    def plot_trend(trend_data: List[Tuple[str, int]], word: str,
                   save_path: str = "trend.png") -> Optional[str]:
        """
        绘制关键词热度趋势折线图

        Args:
            trend_data: [(时间标签, 次数), ...]
            word: 关键词
            save_path: 保存路径

        Returns:
            保存路径，失败返回None
        """
        try:
            import matplotlib
            matplotlib.use('Agg')  # 非交互式后端
            import matplotlib.pyplot as plt

            # 设置中文字体
            Visualizer._set_chinese_font()

            if not trend_data:
                print("无趋势数据")
                return None

            times = [t[0] for t in trend_data]
            counts = [t[1] for t in trend_data]

            plt.figure(figsize=(12, 6))
            plt.plot(times, counts, marker='o', linewidth=2, markersize=6,
                     color='#FF6600', label=word)
            plt.fill_between(range(len(times)), counts, alpha=0.2, color='#FF6600')

            plt.title(f'关键词「{word}」热度趋势', fontsize=14, fontweight='bold')
            plt.xlabel('时间窗口', fontsize=12)
            plt.ylabel('出现次数', fontsize=12)
            plt.xticks(rotation=45, ha='right')
            plt.grid(True, alpha=0.3)
            plt.legend()
            plt.tight_layout()
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            plt.close()
            return save_path
        except ImportError:
            print("警告：matplotlib未安装，无法绘制趋势图")
            return None
        except Exception as e:
            print(f"绘制趋势图失败：{e}")
            return None

    @staticmethod
    def plot_co_occur_graph(graph_data: Dict, save_path: str = "cooccur.png") -> Optional[str]:
        """
        绘制共现网络图

        Args:
            graph_data: {'nodes': [...], 'edges': [...]}
            save_path: 保存路径

        Returns:
            保存路径，失败返回None
        """
        try:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            import matplotlib.patches as mpatches
            import numpy as np

            Visualizer._set_chinese_font()

            nodes = graph_data.get('nodes', [])
            edges = graph_data.get('edges', [])

            if not nodes:
                print("无共现网络数据")
                return None

            # 简单的圆形布局
            n = len(nodes)
            angles = np.linspace(0, 2 * np.pi, n, endpoint=False)
            positions = {}
            for i, node in enumerate(nodes):
                positions[node['id']] = (np.cos(angles[i]), np.sin(angles[i]))

            fig, ax = plt.subplots(figsize=(12, 10))

            # 绘制边
            max_weight = max((e['weight'] for e in edges), default=1)
            for edge in edges:
                src = positions.get(edge['source'])
                tgt = positions.get(edge['target'])
                if src and tgt:
                    lw = edge['weight'] / max_weight * 3 + 0.5
                    ax.plot([src[0], tgt[0]], [src[1], tgt[1]],
                            color='gray', alpha=0.4, linewidth=lw)

            # 绘制节点
            max_freq = max((node['freq'] for node in nodes), default=1)
            for node in nodes:
                pos = positions[node['id']]
                size = node['freq'] / max_freq * 500 + 100
                ax.scatter(pos[0], pos[1], s=size, c='#FF6600',
                           alpha=0.7, edgecolors='darkred', zorder=5)
                ax.annotate(node['id'], pos, fontsize=9, ha='center',
                            va='center', zorder=6)

            ax.set_xlim(-1.3, 1.3)
            ax.set_ylim(-1.3, 1.3)
            ax.set_aspect('equal')
            ax.axis('off')
            ax.set_title('关键词共现网络图', fontsize=14, fontweight='bold')
            plt.tight_layout()
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            plt.close()
            return save_path
        except ImportError:
            print("警告：matplotlib未安装，无法绘制共现网络图")
            return None
        except Exception as e:
            print(f"绘制共现网络图失败：{e}")
            return None

    @staticmethod
    def _find_chinese_font() -> Optional[str]:
        """查找系统中的中文字体"""
        import os
        font_paths = [
            '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
            '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
            '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
            '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc',
            'C:/Windows/Fonts/msyh.ttc',
            'C:/Windows/Fonts/simhei.ttf',
            '/System/Library/Fonts/PingFang.ttc',
        ]
        for path in font_paths:
            if os.path.exists(path):
                return path
        return None

    @staticmethod
    def _set_chinese_font():
        """设置matplotlib中文字体"""
        import matplotlib
        matplotlib.rcParams['font.sans-serif'] = [
            'WenQuanYi Micro Hei', 'WenQuanYi Zen Hei',
            'Noto Sans CJK SC', 'SimHei', 'Microsoft YaHei',
            'PingFang SC', 'Arial Unicode MS', 'DejaVu Sans'
        ]
        matplotlib.rcParams['axes.unicode_minus'] = False
