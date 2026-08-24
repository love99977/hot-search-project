"""
字典树（Trie）自主实现
=======================
又称前缀树，是一种树形数据结构，用于高效存储和检索字符串集合。
用于关键词前缀自动补全功能。

核心知识点：
- 树结构：每个节点存储字符到子节点的映射
- 插入：沿字符路径创建节点，末尾标记is_end
- 搜索：沿字符路径遍历，检查末尾标记
- 前缀查询：定位前缀节点后DFS收集所有词，按词频排序
- max_freq剪枝：每个节点记录子树最大词频，可用于提前终止搜索
- 时间复杂度：插入/搜索 O(L)，L为字符串长度
"""


class TrieNode:
    """字典树节点"""

    def __init__(self):
        self.children = {}       # char -> TrieNode 子节点映射
        self.is_end = False      # 是否为一个关键词的结尾
        self.word = None         # 若is_end为True，存储完整关键词
        self.max_freq = 0        # 该子树中最大词频（用于剪枝优化）


class Trie:
    """自主实现的字典树，支持插入、搜索和前缀查询"""

    def __init__(self):
        self.root = TrieNode()
        self._word_freq = {}  # 存储词频，用于排序

    def insert(self, word, freq=1):
        """
        插入关键词及其频率

        Args:
            word: 关键词
            freq: 词频
        """
        node = self.root
        for char in word:
            if char not in node.children:
                node.children[char] = TrieNode()
            node = node.children[char]
            # 更新路径上的最大频率
            if freq > node.max_freq:
                node.max_freq = freq
        node.is_end = True
        node.word = word
        self._word_freq[word] = freq

    def search(self, word):
        """
        精确搜索关键词是否存在

        Args:
            word: 关键词

        Returns:
            True/False
        """
        node = self.root
        for char in word:
            if char not in node.children:
                return False
            node = node.children[char]
        return node.is_end

    def _collect_words(self, node, prefix, results):
        """
        DFS收集以当前节点为前缀的所有关键词

        Args:
            node: 当前节点
            prefix: 当前前缀
            results: 结果列表（引用传递）
        """
        if node.is_end:
            results.append((node.word, self._word_freq.get(node.word, 0)))
        for char, child in node.children.items():
            self._collect_words(child, prefix + char, results)

    def prefix_search(self, prefix, limit=10):
        """
        前缀搜索：返回以prefix开头的关键词列表，按词频降序排序

        Args:
            prefix: 前缀字符串
            limit: 返回结果数量上限

        Returns:
            [(word, freq), ...] 按词频降序
        """
        node = self.root
        for char in prefix:
            if char not in node.children:
                return []
            node = node.children[char]

        results = []
        self._collect_words(node, prefix, results)
        # 按词频降序排序，取前limit个
        results.sort(key=lambda x: -x[1])
        return results[:limit]

    def update_freq(self, word, new_freq):
        """
        更新关键词频率（用于词频变化时同步更新Trie）

        Args:
            word: 关键词
            new_freq: 新词频
        """
        if word in self._word_freq:
            self._word_freq[word] = new_freq
            # 更新路径上的max_freq
            node = self.root
            for char in word:
                if char not in node.children:
                    return
                node = node.children[char]
                # 重新计算该子树的最大频率
                node.max_freq = self._calc_max_freq(node)

    def _calc_max_freq(self, node):
        """
        计算以node为根的子树中的最大词频

        Args:
            node: 子树根节点

        Returns:
            最大词频
        """
        max_f = 0
        if node.is_end:
            max_f = max(max_f, self._word_freq.get(node.word, 0))
        for child in node.children.values():
            max_f = max(max_f, self._calc_max_freq(child))
        return max_f

    def get_all_words(self):
        """
        获取所有插入的关键词

        Returns:
            [(word, freq), ...]
        """
        results = []
        self._collect_words(self.root, "", results)
        return results

    def __contains__(self, word):
        """支持 in 运算符"""
        return self.search(word)
