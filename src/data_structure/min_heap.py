"""
小顶堆（MinHeap）自主实现
==========================
基于数组实现的完全二叉树，堆顶为最小元素。
用于动态维护Top K热搜榜：堆中存储热度最高的K个词，堆顶是第K大的词（最小值）。

核心知识点：
- 堆性质：父节点值 <= 子节点值
- 上浮调整（_sift_up）：插入新元素时向上调整
- 下沉调整（_sift_down）：删除/替换堆顶时向下调整
- Top K维护：堆大小固定为K，新元素大于堆顶时替换堆顶
- 时间复杂度：插入/删除 O(log K)，查询堆顶 O(1)
"""


class MinHeap:
    """自主实现的小顶堆，用于Top K维护"""

    def __init__(self, max_size):
        """
        初始化小顶堆

        Args:
            max_size: 堆的最大容量（即K值）
        """
        self.heap = []  # 存储 (freq, word)，按freq排序
        self.max_size = max_size
        # word -> index in heap，用于快速定位和更新
        self._word_to_idx = {}

    def _sift_up(self, idx):
        """
        上浮调整：将idx位置的元素向上移动，保持堆性质

        不断与父节点比较，若比父节点小则交换，直到满足堆性质或到达根节点。
        """
        while idx > 0:
            parent = (idx - 1) // 2
            if self.heap[idx][0] < self.heap[parent][0]:
                # 交换当前节点与父节点
                self.heap[idx], self.heap[parent] = self.heap[parent], self.heap[idx]
                # 更新索引映射
                self._word_to_idx[self.heap[idx][1]] = idx
                self._word_to_idx[self.heap[parent][1]] = parent
                idx = parent
            else:
                break

    def _sift_down(self, idx):
        """
        下沉调整：将idx位置的元素向下移动，保持堆性质

        不断与较小的子节点比较，若比子节点大则交换，直到满足堆性质或到达叶子。
        """
        n = len(self.heap)
        while True:
            left = 2 * idx + 1
            right = 2 * idx + 2
            smallest = idx

            # 找到当前节点与左右子节点中的最小值
            if left < n and self.heap[left][0] < self.heap[smallest][0]:
                smallest = left
            if right < n and self.heap[right][0] < self.heap[smallest][0]:
                smallest = right

            if smallest != idx:
                # 交换
                self.heap[idx], self.heap[smallest] = self.heap[smallest], self.heap[idx]
                self._word_to_idx[self.heap[idx][1]] = idx
                self._word_to_idx[self.heap[smallest][1]] = smallest
                idx = smallest
            else:
                break

    def push(self, freq, word):
        """
        插入元素：若堆未满则直接插入，若已满则与堆顶比较

        Top K维护策略：
        - 词已在堆中：更新其频率并调整堆
        - 词不在堆中且堆未满：直接插入
        - 词不在堆中且堆已满：若新频率 > 堆顶频率，替换堆顶；否则忽略

        Args:
            freq: 词频
            word: 关键词
        """
        # 如果词已在堆中，更新其频率
        if word in self._word_to_idx:
            idx = self._word_to_idx[word]
            old_freq = self.heap[idx][0]
            if freq > old_freq:
                self.heap[idx] = (freq, word)
                # 频率增大，可能需要先上浮再下沉（保险起见都做）
                self._sift_up(idx)
                self._sift_down(idx)
            return

        if len(self.heap) < self.max_size:
            # 堆未满，直接插入
            self.heap.append((freq, word))
            self._word_to_idx[word] = len(self.heap) - 1
            self._sift_up(len(self.heap) - 1)
        elif freq > self.heap[0][0]:
            # 堆已满，且新词频大于堆顶（最小值），替换堆顶
            old_word = self.heap[0][1]
            del self._word_to_idx[old_word]
            self.heap[0] = (freq, word)
            self._word_to_idx[word] = 0
            self._sift_down(0)

    def pop(self):
        """
        弹出堆顶元素（最小频率）

        Returns:
            (freq, word) 元组，堆为空返回None
        """
        if not self.heap:
            return None

        result = self.heap[0]
        del self._word_to_idx[result[1]]

        if len(self.heap) == 1:
            self.heap.pop()
        else:
            # 用最后一个元素替换堆顶，然后下沉
            self.heap[0] = self.heap.pop()
            self._word_to_idx[self.heap[0][1]] = 0
            self._sift_down(0)

        return result

    def peek(self):
        """
        查看堆顶元素（不弹出）

        Returns:
            (freq, word) 元组，堆为空返回None
        """
        return self.heap[0] if self.heap else None

    def size(self):
        """返回堆中元素数量"""
        return len(self.heap)

    def is_full(self):
        """判断堆是否已满"""
        return len(self.heap) >= self.max_size

    def get_all(self):
        """
        获取堆中所有元素（按频率降序排列）

        Returns:
            [(word, freq), ...] 按词频降序
        """
        # 注意：heap中存储的是(freq, word)，返回时转为(word, freq)
        return [(word, freq) for freq, word in sorted(self.heap, key=lambda x: -x[0])]

    def __len__(self):
        return len(self.heap)

    def __contains__(self, word):
        return word in self._word_to_idx
