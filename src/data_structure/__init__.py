"""
数据结构模块
============
自主实现的核心数据结构，禁止调用第三方算法库。

包含：
- HashTable：链地址法哈希表，用于词频统计
- MinHeap：小顶堆，用于Top K热搜榜维护
- Trie：字典树，用于前缀自动补全
"""

from .hash_table import HashTable
from .min_heap import MinHeap
from .trie import Trie, TrieNode

__all__ = ["HashTable", "MinHeap", "Trie", "TrieNode"]
