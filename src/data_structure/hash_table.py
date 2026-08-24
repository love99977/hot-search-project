"""
哈希表（HashTable）自主实现
============================
采用链地址法（Separate Chaining）解决哈希冲突。
用于存储关键词 -> 词频的映射，支持动态扩容。

核心知识点：
- 哈希函数：使用Python内置hash()取模
- 冲突解决：每个桶是一个链表，冲突元素追加到链表
- 动态扩容：负载因子超过0.75时容量翻倍并重新哈希
- 时间复杂度：平均O(1)，最坏O(n)
"""


class HashTable:
    """自主实现的哈希表，采用链地址法解决冲突"""

    def __init__(self, capacity=10007):
        """
        初始化哈希表

        Args:
            capacity: 桶的数量，建议使用质数减少冲突
        """
        self.capacity = capacity
        # 每个桶是一个链表（列表），存储 (key, value) 元组
        self.table = [[] for _ in range(capacity)]
        self.size = 0  # 存储的键值对总数
        self.load_factor = 0.75  # 负载因子阈值

    def _hash(self, key):
        """
        哈希函数：计算键的哈希值并取模

        Args:
            key: 字符串键

        Returns:
            桶索引（0 ~ capacity-1）
        """
        return abs(hash(key)) % self.capacity

    def _resize(self):
        """
        扩容：当负载因子超过阈值时，将容量翻倍并重新哈希所有元素
        """
        if self.size / self.capacity < self.load_factor:
            return

        old_table = self.table
        self.capacity = self.capacity * 2
        self.table = [[] for _ in range(self.capacity)]
        self.size = 0

        # 重新哈希所有元素
        for bucket in old_table:
            for key, value in bucket:
                self.put(key, value)

    def put(self, key, value):
        """
        插入或更新键值对

        Args:
            key: 关键词
            value: 词频
        """
        idx = self._hash(key)
        # 遍历链表查找是否已存在该键
        for i, (k, v) in enumerate(self.table[idx]):
            if k == key:
                self.table[idx][i] = (key, value)  # 更新已有键
                return
        # 键不存在，追加到链表
        self.table[idx].append((key, value))
        self.size += 1
        self._resize()

    def get(self, key):
        """
        获取键对应的值

        Args:
            key: 关键词

        Returns:
            词频，若不存在返回 -1
        """
        idx = self._hash(key)
        for k, v in self.table[idx]:
            if k == key:
                return v
        return -1

    def contains(self, key):
        """
        判断键是否存在

        Args:
            key: 关键词

        Returns:
            True/False
        """
        return self.get(key) != -1

    def remove(self, key):
        """
        删除键值对

        Args:
            key: 关键词

        Returns:
            成功返回True，键不存在返回False
        """
        idx = self._hash(key)
        for i, (k, v) in enumerate(self.table[idx]):
            if k == key:
                del self.table[idx][i]
                self.size -= 1
                return True
        return False

    def keys(self):
        """
        返回所有键的列表

        Returns:
            所有关键词的列表
        """
        result = []
        for bucket in self.table:
            for k, v in bucket:
                result.append(k)
        return result

    def items(self):
        """
        返回所有键值对的列表

        Returns:
            [(key, value), ...]
        """
        result = []
        for bucket in self.table:
            for k, v in bucket:
                result.append((k, v))
        return result

    def __len__(self):
        """返回键值对数量"""
        return self.size

    def __contains__(self, key):
        """支持 in 运算符"""
        return self.contains(key)

    def __getitem__(self, key):
        """支持 ht[key] 取值"""
        return self.get(key)

    def __setitem__(self, key, value):
        """支持 ht[key] = value 赋值"""
        self.put(key, value)
