"""
核心引擎（HotSearchEngine）
============================
算法组核心模块，基于自主实现的数据结构，实现实时热搜榜与舆情分析的全部算法逻辑。

基础功能（7项，80分）：
1. 数据加载与预处理：CSV/TXT加载、分词、停用词过滤
2. 哈希表词频统计：自主实现HashTable存储关键词->次数
3. 动态热搜榜Top K：自主实现MinHeap维护K个热搜词
4. 关键词热度查询：返回词频及最近文本样例
5. 前缀自动补全：自主实现Trie树前缀匹配，按热度排序
6. 舆情趋势分析：关键词热度随时间变化的时间序列
7. （GUI在app.py中实现）

扩展功能（加分项）：
A. 共现网络分析：构建关键词共现图，查询最相关词
B. 热词突发检测：滑动窗口检测词频突增词
"""

import re
import time
import csv
from collections import defaultdict
from typing import List, Tuple, Dict, Optional

from src.data_structure.hash_table import HashTable
from src.data_structure.min_heap import MinHeap
from src.data_structure.trie import Trie


class HotSearchEngine:
    """实时热搜榜与舆情分析系统核心引擎"""

    def __init__(self, top_k: int = 10):
        """
        初始化引擎

        Args:
            top_k: 热搜榜容量
        """
        self.top_k = top_k

        # ===== 自主实现的数据结构 =====
        self.word_count = HashTable(capacity=20000)  # 词频哈希表
        self.heap = MinHeap(max_size=top_k)           # Top K小顶堆
        self.trie = Trie()                            # 字典树

        # ===== 辅助数据结构 =====
        self.texts = []                          # 存储 (timestamp, source, content)
        self.word_time_series = defaultdict(list)  # 词 -> [(时间窗口, 计数), ...]
        self.stopwords = set()                   # 停用词集合
        self.total_words = 0                     # 总词数
        self.time_window = 3600                  # 时间窗口：1小时（秒）

        # 中文技术词典（用于最大匹配分词）
        self.tech_dict = self._init_tech_dict()
        self.max_word_len = max(len(w) for w in self.tech_dict)  # 词典中最长词长度

        # ===== 扩展功能A：共现网络 =====
        # co_occur[word1][word2] = 共现次数
        self.co_occur = defaultdict(lambda: defaultdict(int))

        # 加载默认停用词
        self._load_default_stopwords()

    # ============================================================
    # 停用词管理
    # ============================================================

    def _init_tech_dict(self):
        """
        初始化中文技术词典（用于最大匹配分词）

        包含数据结构课程及IT领域常见术语，确保关键词能被正确切分。
        """
        return {
            # 数据结构
            '数据结构', '哈希表', '散列表', '小顶堆', '大顶堆', '最小堆', '最大堆',
            '字典树', '前缀树', 'Trie树', '链表', '数组', '栈', '队列', '双端队列',
            '二叉树', '平衡树', '红黑树', 'B树', 'B+树', '图', '邻接表', '邻接矩阵',
            '并查集', '跳表', '布隆过滤器',
            # 算法
            '算法', '排序', '查找', '搜索', '递归', '迭代', '分治', '动态规划',
            '贪心算法', '回溯', '广度优先', '深度优先', 'BFS', 'DFS', 'Dijkstra',
            '拓扑排序', '最短路径', '最小生成树', '二分查找', '快速排序', '归并排序',
            '堆排序', '冒泡排序', '插入排序', '选择排序', '时间复杂度', '空间复杂度',
            '大O表示法',
            # 课程设计相关
            '课程设计', '项目', '系统', '功能', '模块', '接口', '设计', '实现',
            '测试', '调试', '优化', '性能', '效率', '需求分析', '系统设计',
            '架构设计', '详细设计', '编码', '部署', '维护',
            # 热搜舆情相关
            '热搜', '热搜榜', '舆情', '舆情分析', '词频', '词频统计', 'TopK',
            'Top K', '自动补全', '前缀匹配', '趋势', '趋势分析', '共现', '共现网络',
            '突发检测', '热词', '关键词', '文本', '分词', '停用词', '过滤',
            '时间窗口', '时间序列', '实时', '流式处理',
            # 编程语言与技术
            'Python', 'Java', 'C++', '编程语言', '编程', '代码', '程序', '软件开发',
            '面向对象', '函数式', '模块化', '封装', '继承', '多态',
            # GUI相关
            'GUI', '界面', '桌面应用', 'Tkinter', 'PyQt', 'Qt', 'Swing', 'JavaFX',
            '菜单', '按钮', '输入框', '列表', '对话框', '事件', '回调',
            # 其他IT术语
            '大数据', '人工智能', '机器学习', '深度学习', '神经网络', '数据挖掘',
            '数据库', 'SQL', 'NoSQL', 'Redis', 'MySQL', 'MongoDB',
            '云计算', '分布式', '微服务', '容器', 'Docker', 'Kubernetes',
            '版本控制', 'Git', 'GitHub', '提交', '分支', '合并',
            '操作系统', '进程', '线程', '协程', '内存', 'CPU', '文件系统',
            '计算机网络', 'TCP', 'IP', 'HTTP', 'HTTPS', 'DNS', '协议',
            '软件', '硬件', '服务器', '客户端', '前端', '后端', '全栈',
            '开源', '框架', '库', 'API', '文档', '注释', '规范',
            '学习', '知识', '技能', '经验', '教程', '入门', '进阶', '精通',
            '学生', '老师', '同学', '团队', '小组', '分工', '合作',
            '答辩', '演示', '视频', '报告', '文档', 'PPT', '作业',
            '怀化学院', '计算机', '大数据专业',
        }

    def _load_default_stopwords(self):
        """加载默认中文停用词"""
        default_stopwords = {
            '的', '了', '是', '在', '与', '或', '和', '及', '等', '都',
            '也', '就', '而', '但', '且', '还', '更', '很', '太', '非常',
            '十分', '比较', '相当', '最', '极', '特别', '实在', '确实',
            '真正', '一', '二', '三', '着', '过', '吧', '吗', '呢', '啊',
            '哦', '嗯', '呀', '哇', '哈', '么', '之', '其', '此', '那',
            '这', '有', '无', '不', '没', '被', '把', '让', '使', '将',
            '从', '到', '向', '对', '为', '以', '于', '由', '因', '所以',
            '如果', '虽然', '但是', '因为', '可以', '能够', '应该', '需要',
            '我们', '你们', '他们', '她们', '它们', '自己', '什么', '怎么',
            '为什么', '哪里', '哪个', '哪些', '这个', '那个', '这些', '那些',
            '一个', '一些', '一下', '一样', '一直', '已经', '正在', '将要',
            '会', '要', '能', '可', '去', '来', '做', '说', '看', '想',
            '知道', '觉得', '认为', '发现', '表示', '成为', '进行', '通过',
            '使用', '利用', '采用', '根据', '按照', '关于', '对于', '以及',
            '或者', '并且', '然后', '接着', '随后', '最终', '终于', '其实',
            '当然', '显然', '显然', '可能', '也许', '或许', '大概', '几乎',
            '至少', '最多', '更多', '更少', '另外', '此外', '同时', '然而',
            '因此', '于是', '总之', '综上', '首先', '其次', '最后', '再次',
        }
        self.stopwords = default_stopwords

    def load_stopwords_from_file(self, filepath: str) -> bool:
        """
        从文件加载停用词（每行一个词）

        Args:
            filepath: 停用词文件路径

        Returns:
            成功返回True
        """
        try:
            # 尝试多种编码
            for encoding in ['utf-8', 'gbk', 'gb2312']:
                try:
                    with open(filepath, 'r', encoding=encoding) as f:
                        for line in f:
                            word = line.strip()
                            if word:
                                self.stopwords.add(word)
                    return True
                except UnicodeDecodeError:
                    continue
            return False
        except Exception as e:
            print(f"加载停用词失败：{e}")
            return False

    # ============================================================
    # 数据预处理：分词
    # ============================================================

    def _tokenize(self, text: str) -> List[str]:
        """
        分词：英文按单词切分，中文使用基于技术词典的最大匹配法切分

        分词策略：
        1. 先按非字母数字分割，得到英文单词和中文连续片段
        2. 英文单词保留原样
        3. 中文连续片段使用最大匹配法（优先匹配最长技术词典词）
        4. 词典中未匹配的中文字符，使用双字切分（bigram）
        5. 过滤停用词和单字符

        Args:
            text: 原始文本

        Returns:
            分词后的关键词列表
        """
        # 先匹配英文单词和中文连续片段
        pattern = r'[a-zA-Z]+|[\u4e00-\u9fa5]+'
        raw_tokens = re.findall(pattern, text)

        result = []
        for token in raw_tokens:
            if re.match(r'^[a-zA-Z]+$', token):
                # 英文单词直接保留
                if token not in self.stopwords and len(token) > 1:
                    result.append(token)
            else:
                # 中文片段：最大匹配分词
                chinese_tokens = self._max_match_segment(token)
                result.extend(chinese_tokens)

        return result

    def _max_match_segment(self, text: str) -> List[str]:
        """
        中文最大匹配分词（正向最大匹配）

        算法：
        1. 从左到右扫描文本
        2. 每次取最长max_word_len个子串，尝试匹配词典
        3. 若匹配成功，输出该词并跳过对应长度
        4. 若匹配失败，取1个字符（单字后续会被过滤），并尝试双字切分
        5. 未匹配的连续单字区域使用bigram切分

        Args:
            text: 中文字符串

        Returns:
            分词结果列表
        """
        result = []
        i = 0
        n = len(text)

        while i < n:
            matched = False
            # 从最长可能长度开始尝试匹配
            max_len = min(self.max_word_len, n - i)
            for length in range(max_len, 1, -1):
                word = text[i:i + length]
                if word in self.tech_dict:
                    result.append(word)
                    i += length
                    matched = True
                    break

            if not matched:
                # 未匹配到词典词，尝试双字切分
                if i + 1 < n:
                    bigram = text[i:i + 2]
                    # 双字词如果不在停用词中则保留
                    if bigram not in self.stopwords:
                        result.append(bigram)
                i += 1

        # 过滤停用词和单字符
        return [t for t in result if t not in self.stopwords and len(t) > 1]

    def _get_time_window(self, timestamp: int) -> int:
        """
        获取时间窗口索引（按小时聚合）

        Args:
            timestamp: Unix时间戳（秒）

        Returns:
            时间窗口索引
        """
        return timestamp // self.time_window

    # ============================================================
    # 核心功能1：数据加载与预处理
    # ============================================================

    def load_data(self, filepath: str) -> bool:
        """
        从CSV文件批量加载数据

        CSV格式要求：包含 timestamp, source, content 三列
        timestamp 可以是Unix时间戳（整数）或 "YYYY-MM-DD HH:MM:SS" 格式

        Args:
            filepath: CSV文件路径

        Returns:
            成功返回True
        """
        try:
            # 尝试多种编码
            for encoding in ['utf-8', 'gbk', 'gb2312']:
                try:
                    with open(filepath, 'r', encoding=encoding) as f:
                        reader = csv.DictReader(f)
                        for row in reader:
                            # 解析时间戳
                            ts_str = row.get('timestamp', '').strip()
                            timestamp = self._parse_timestamp(ts_str)

                            source = row.get('source', 'unknown')
                            content = row.get('content', '').strip()

                            if content:
                                self.update_text(content, timestamp, source)
                    print(f"数据加载完成，共处理 {len(self.texts)} 条文本")
                    return True
                except UnicodeDecodeError:
                    continue
            return False
        except Exception as e:
            print(f"加载数据失败：{e}")
            return False

    def _parse_timestamp(self, ts_str: str) -> int:
        """
        解析时间戳字符串，支持Unix时间戳和日期时间格式

        Args:
            ts_str: 时间戳字符串

        Returns:
            Unix时间戳（秒）
        """
        if not ts_str:
            return int(time.time())

        # 尝试纯数字（Unix时间戳）
        try:
            return int(ts_str)
        except ValueError:
            pass

        # 尝试 "YYYY-MM-DD HH:MM:SS" 格式
        try:
            from datetime import datetime
            dt = datetime.strptime(ts_str, '%Y-%m-%d %H:%M:%S')
            return int(dt.timestamp())
        except ValueError:
            pass

        # 尝试 "YYYY-MM-DD" 格式
        try:
            from datetime import datetime
            dt = datetime.strptime(ts_str, '%Y-%m-%d')
            return int(dt.timestamp())
        except ValueError:
            pass

        return int(time.time())

    # ============================================================
    # 核心功能2 & 3：增量更新（词频统计 + Top K维护）
    # ============================================================

    def update_text(self, content: str, timestamp: int = None, source: str = 'unknown'):
        """
        增量添加一条文本，更新所有数据结构

        这是系统的核心入口，每次调用会：
        1. 存储原始文本
        2. 分词并过滤停用词
        3. 更新哈希表词频
        4. 更新Trie树
        5. 更新时间序列
        6. 更新Top K堆
        7. 更新共现网络（扩展功能A）

        Args:
            content: 文本内容
            timestamp: 时间戳（秒），默认使用当前时间
            source: 数据来源
        """
        if timestamp is None:
            timestamp = int(time.time())

        # 存储原始文本
        self.texts.append((timestamp, source, content))

        # 分词
        tokens = self._tokenize(content)

        # 获取时间窗口
        window = self._get_time_window(timestamp)

        # 去重（同一条文本中相同词只计一次共现，但词频按实际出现次数）
        # 词频按实际出现次数统计
        token_freq_in_text = defaultdict(int)
        for token in tokens:
            token_freq_in_text[token] += 1

        # 更新词频、Trie、时间序列、堆
        for token, count in token_freq_in_text.items():
            # 更新哈希表词频
            old_freq = self.word_count.get(token)
            new_freq = old_freq + count if old_freq != -1 else count
            self.word_count.put(token, new_freq)

            # 更新Trie（若词已存在则更新频率，否则插入）
            if self.trie.search(token):
                self.trie.update_freq(token, new_freq)
            else:
                self.trie.insert(token, new_freq)

            # 更新时间序列
            self.word_time_series[token].append((window, count))

            # 更新Top K堆
            self.heap.push(new_freq, token)

            self.total_words += count

        # ===== 扩展功能A：共现网络更新 =====
        # 对文本中去重后的关键词两两组合，累加共现次数
        unique_tokens = list(set(tokens))
        for i in range(len(unique_tokens)):
            for j in range(i + 1, len(unique_tokens)):
                w1, w2 = unique_tokens[i], unique_tokens[j]
                if w1 != w2:
                    self.co_occur[w1][w2] += 1
                    self.co_occur[w2][w1] += 1

    # ============================================================
    # 核心功能3：动态热搜榜Top K
    # ============================================================

    def get_topk(self, k: int = None) -> List[Tuple[str, int]]:
        """
        获取热搜榜Top K

        Args:
            k: 返回数量，默认使用初始化时的top_k

        Returns:
            [(关键词, 词频), ...] 按词频降序排列
        """
        if k is None:
            k = self.top_k
        results = self.heap.get_all()
        return results[:k]

    # ============================================================
    # 核心功能4：关键词热度查询
    # ============================================================

    def query_word(self, word: str) -> Dict:
        """
        查询关键词信息，包含词频和关联文本样例

        Args:
            word: 关键词

        Returns:
            {
                'freq': 词频,
                'exists': 是否存在,
                'samples': [(timestamp, source, content), ...] 关联文本样例（最多5条）
            }
        """
        freq = self.word_count.get(word)
        if freq == -1:
            return {'freq': 0, 'exists': False, 'samples': []}

        # 查找包含该词的文本样例（最多5条）
        samples = []
        for ts, src, content in self.texts:
            if word in content and len(samples) < 5:
                samples.append((ts, src, content))

        return {
            'freq': freq,
            'exists': True,
            'samples': samples
        }

    # ============================================================
    # 核心功能5：前缀自动补全
    # ============================================================

    def prefix_search(self, prefix: str, limit: int = 10) -> List[Tuple[str, int]]:
        """
        前缀自动补全：基于Trie树的前缀匹配，按热度排序返回

        Args:
            prefix: 前缀字符串
            limit: 返回结果数量上限

        Returns:
            [(关键词, 词频), ...] 按词频降序排列
        """
        return self.trie.prefix_search(prefix, limit)

    # ============================================================
    # 核心功能6：舆情趋势分析
    # ============================================================

    def get_trend(self, word: str) -> List[Tuple[int, int]]:
        """
        获取关键词的时间序列趋势（按时间窗口聚合）

        Args:
            word: 关键词

        Returns:
            [(时间窗口索引, 该窗口内出现次数), ...] 按时间窗口升序
        """
        if word not in self.word_time_series:
            return []

        # 聚合同一窗口内的计数
        window_counts = defaultdict(int)
        for window, count in self.word_time_series[word]:
            window_counts[window] += count

        # 按窗口排序返回
        return sorted(window_counts.items())

    def get_trend_with_time(self, word: str) -> List[Tuple[str, int]]:
        """
        获取关键词趋势，时间窗口转换为可读时间字符串

        Args:
            word: 关键词

        Returns:
            [("YYYY-MM-DD HH:00", 次数), ...]
        """
        from datetime import datetime
        trend = self.get_trend(word)
        result = []
        for window, count in trend:
            ts = window * self.time_window
            dt = datetime.fromtimestamp(ts)
            time_str = dt.strftime('%m-%d %H:00')
            result.append((time_str, count))
        return result

    # ============================================================
    # 扩展功能A：共现网络分析
    # ============================================================

    def get_co_occur(self, word: str, top_n: int = 10) -> List[Tuple[str, int]]:
        """
        获取与指定词共现最频繁的N个词（共现网络分析）

        Args:
            word: 目标关键词
            top_n: 返回数量

        Returns:
            [(相关词, 共现次数), ...] 按共现次数降序
        """
        if word not in self.co_occur:
            return []
        return sorted(self.co_occur[word].items(), key=lambda x: -x[1])[:top_n]

    def get_co_occur_graph(self, top_words: int = 20, top_edges: int = 50) -> Dict:
        """
        获取共现网络图数据（用于可视化）

        Args:
            top_words: 取热度最高的N个词作为节点
            top_edges: 最多返回M条边

        Returns:
            {
                'nodes': [{'id': word, 'freq': freq}, ...],
                'edges': [{'source': w1, 'target': w2, 'weight': count}, ...]
            }
        """
        # 取热度最高的词
        topk = self.get_topk(top_words)
        node_set = set(word for word, _ in topk)
        nodes = [{'id': word, 'freq': freq} for word, freq in topk]

        # 收集这些词之间的共现边
        edges = []
        for word, _ in topk:
            if word in self.co_occur:
                for other, count in self.co_occur[word].items():
                    if other in node_set and word < other:  # 避免重复
                        edges.append({'source': word, 'target': other, 'weight': count})

        # 按权重排序，取前top_edges
        edges.sort(key=lambda x: -x['weight'])
        edges = edges[:top_edges]

        return {'nodes': nodes, 'edges': edges}

    # ============================================================
    # 扩展功能B：热词突发检测
    # ============================================================

    def detect_burst(self, window_size: int = 3600, threshold: float = 2.0,
                     min_freq: int = 5) -> List[Tuple[str, float]]:
        """
        检测突发热词（热词突发检测）

        算法：滑动窗口比较法
        - 计算当前时间窗口内的词频
        - 与历史基线窗口（最近3个窗口）比较
        - 若突增倍数超过阈值则判定为突发

        Args:
            window_size: 滑动窗口大小（秒），默认1小时
            threshold: 突增阈值（当前/历史比例），默认2.0
            min_freq: 最小词频过滤，避免低频词误报

        Returns:
            [(词, 突增倍数), ...] 按突增倍数降序
        """
        current_time = int(time.time())
        current_window = current_time // self.time_window

        burst_words = []

        for word in self.word_count.keys():
            freq = self.word_count.get(word)
            if freq < min_freq:  # 过滤低频词
                continue

            # 计算当前窗口和历史窗口的词频
            history = self.word_time_series.get(word, [])
            current_count = 0
            history_count = 0

            for window, count in history:
                if window == current_window:
                    current_count += count
                elif current_window - 3 <= window < current_window:
                    history_count += count

            # 计算历史平均（3个窗口）
            history_avg = history_count / 3 if history_count > 0 else 0

            if history_avg > 0:
                ratio = current_count / history_avg
                if ratio > threshold:
                    burst_words.append((word, round(ratio, 2)))

        return sorted(burst_words, key=lambda x: -x[1])

    # ============================================================
    # 系统统计
    # ============================================================

    def get_stats(self) -> Dict:
        """
        获取系统统计信息

        Returns:
            统计信息字典
        """
        return {
            'total_texts': len(self.texts),
            'total_words': self.total_words,
            'unique_words': self.word_count.size,
            'top_k': self.top_k,
            'heap_size': self.heap.size(),
        }

    def reset(self):
        """重置引擎，清空所有数据"""
        self.word_count = HashTable(capacity=20000)
        self.heap = MinHeap(max_size=self.top_k)
        self.trie = Trie()
        self.texts = []
        self.word_time_series = defaultdict(list)
        self.co_occur = defaultdict(lambda: defaultdict(int))
        self.total_words = 0
