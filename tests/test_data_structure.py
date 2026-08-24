"""
数据结构单元测试
=================
测试自主实现的哈希表、小顶堆、字典树。
运行方式：python -m pytest tests/test_data_structure.py -v
或：python tests/test_data_structure.py
"""

import unittest
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.data_structure.hash_table import HashTable
from src.data_structure.min_heap import MinHeap
from src.data_structure.trie import Trie


class TestHashTable(unittest.TestCase):
    """哈希表测试"""

    def test_put_and_get(self):
        """测试插入和查询"""
        ht = HashTable(capacity=10)
        ht.put("python", 5)
        ht.put("data", 3)
        self.assertEqual(ht.get("python"), 5)
        self.assertEqual(ht.get("data"), 3)
        self.assertEqual(ht.get("nonexist"), -1)

    def test_update(self):
        """测试更新已有键"""
        ht = HashTable(capacity=10)
        ht.put("python", 5)
        ht.put("python", 10)
        self.assertEqual(ht.get("python"), 10)
        self.assertEqual(ht.size, 1)

    def test_remove(self):
        """测试删除"""
        ht = HashTable(capacity=10)
        ht.put("python", 5)
        self.assertTrue(ht.remove("python"))
        self.assertEqual(ht.get("python"), -1)
        self.assertFalse(ht.remove("nonexist"))

    def test_contains(self):
        """测试包含判断"""
        ht = HashTable(capacity=10)
        ht.put("python", 5)
        self.assertTrue(ht.contains("python"))
        self.assertFalse(ht.contains("java"))

    def test_keys_and_items(self):
        """测试获取所有键和键值对"""
        ht = HashTable(capacity=10)
        ht.put("a", 1)
        ht.put("b", 2)
        ht.put("c", 3)
        self.assertEqual(len(ht.keys()), 3)
        self.assertEqual(len(ht.items()), 3)

    def test_resize(self):
        """测试动态扩容"""
        ht = HashTable(capacity=5)
        ht.load_factor = 0.5  # 降低阈值便于触发扩容
        for i in range(20):
            ht.put(f"key{i}", i)
        self.assertEqual(ht.size, 20)
        for i in range(20):
            self.assertEqual(ht.get(f"key{i}"), i)

    def test_collision(self):
        """测试哈希冲突处理（小容量强制冲突）"""
        ht = HashTable(capacity=3)
        ht.put("a", 1)
        ht.put("b", 2)
        ht.put("c", 3)
        ht.put("d", 4)
        ht.put("e", 5)
        self.assertEqual(ht.get("a"), 1)
        self.assertEqual(ht.get("b"), 2)
        self.assertEqual(ht.get("c"), 3)
        self.assertEqual(ht.get("d"), 4)
        self.assertEqual(ht.get("e"), 5)

    def test_len_and_contains_operator(self):
        """测试len和in运算符"""
        ht = HashTable(capacity=10)
        ht.put("a", 1)
        ht.put("b", 2)
        self.assertEqual(len(ht), 2)
        self.assertTrue("a" in ht)
        self.assertFalse("c" in ht)

    def test_getitem_setitem(self):
        """测试下标运算符"""
        ht = HashTable(capacity=10)
        ht["python"] = 10
        self.assertEqual(ht["python"], 10)


class TestMinHeap(unittest.TestCase):
    """小顶堆测试"""

    def test_push_and_peek(self):
        """测试插入和查看堆顶"""
        heap = MinHeap(max_size=3)
        heap.push(5, "a")
        heap.push(3, "b")
        heap.push(7, "c")
        self.assertEqual(heap.peek(), (3, "b"))  # 堆顶为最小值

    def test_topk(self):
        """测试Top K维护"""
        heap = MinHeap(max_size=3)
        heap.push(5, "a")
        heap.push(3, "b")
        heap.push(7, "c")
        heap.push(9, "d")  # 9 > 3，替换堆顶
        self.assertEqual(heap.peek(), (5, "a"))  # 新的堆顶是5
        result = heap.get_all()
        self.assertEqual(len(result), 3)
        # 验证结果按降序排列
        freqs = [f for _, f in result]
        self.assertEqual(freqs, sorted(freqs, reverse=True))

    def test_update_freq(self):
        """测试更新已有词的频率"""
        heap = MinHeap(max_size=2)
        heap.push(5, "a")
        heap.push(3, "b")
        heap.push(10, "a")  # 更新a的频率
        self.assertEqual(heap.peek(), (3, "b"))
        result = heap.get_all()
        a_freq = dict(result).get("a")
        self.assertEqual(a_freq, 10)

    def test_pop(self):
        """测试弹出堆顶"""
        heap = MinHeap(max_size=5)
        heap.push(5, "a")
        heap.push(3, "b")
        heap.push(7, "c")
        self.assertEqual(heap.pop(), (3, "b"))
        self.assertEqual(heap.size(), 2)
        self.assertEqual(heap.peek(), (5, "a"))

    def test_empty_heap(self):
        """测试空堆操作"""
        heap = MinHeap(max_size=3)
        self.assertIsNone(heap.peek())
        self.assertIsNone(heap.pop())
        self.assertEqual(heap.size(), 0)
        self.assertFalse(heap.is_full())

    def test_size_and_full(self):
        """测试堆大小和满判断"""
        heap = MinHeap(max_size=2)
        heap.push(1, "a")
        self.assertFalse(heap.is_full())
        heap.push(2, "b")
        self.assertTrue(heap.is_full())
        self.assertEqual(heap.size(), 2)

    def test_lower_freq_ignored(self):
        """测试低频率元素被忽略"""
        heap = MinHeap(max_size=2)
        heap.push(5, "a")
        heap.push(10, "b")
        heap.push(3, "c")  # 3 < 5(堆顶)，应被忽略
        self.assertEqual(heap.size(), 2)
        result = heap.get_all()
        words = [w for w, _ in result]
        self.assertIn("a", words)
        self.assertIn("b", words)
        self.assertNotIn("c", words)


class TestTrie(unittest.TestCase):
    """字典树测试"""

    def test_insert_and_search(self):
        """测试插入和精确搜索"""
        trie = Trie()
        trie.insert("python", 5)
        trie.insert("data", 3)
        self.assertTrue(trie.search("python"))
        self.assertTrue(trie.search("data"))
        self.assertFalse(trie.search("py"))
        self.assertFalse(trie.search("java"))

    def test_prefix_search(self):
        """测试前缀搜索"""
        trie = Trie()
        trie.insert("python", 5)
        trie.insert("pytorch", 7)
        trie.insert("pypi", 2)
        results = trie.prefix_search("py", limit=3)
        self.assertEqual(len(results), 3)
        # 按词频降序，pytorch(7)应在最前
        self.assertEqual(results[0][0], "pytorch")

    def test_prefix_search_limit(self):
        """测试前缀搜索数量限制"""
        trie = Trie()
        trie.insert("python", 5)
        trie.insert("pytorch", 7)
        trie.insert("pypi", 2)
        trie.insert("pygame", 4)
        results = trie.prefix_search("py", limit=2)
        self.assertEqual(len(results), 2)

    def test_prefix_no_match(self):
        """测试无匹配前缀"""
        trie = Trie()
        trie.insert("python", 5)
        results = trie.prefix_search("java")
        self.assertEqual(results, [])

    def test_update_freq(self):
        """测试更新词频"""
        trie = Trie()
        trie.insert("python", 5)
        trie.update_freq("python", 15)
        results = trie.prefix_search("py")
        self.assertEqual(results[0][1], 15)

    def test_get_all_words(self):
        """测试获取所有词"""
        trie = Trie()
        trie.insert("a", 1)
        trie.insert("ab", 2)
        trie.insert("abc", 3)
        all_words = trie.get_all_words()
        self.assertEqual(len(all_words), 3)

    def test_contains_operator(self):
        """测试in运算符"""
        trie = Trie()
        trie.insert("python", 5)
        self.assertTrue("python" in trie)
        self.assertFalse("java" in trie)

    def test_chinese_words(self):
        """测试中文关键词"""
        trie = Trie()
        trie.insert("数据结构", 10)
        trie.insert("数据库", 5)
        trie.insert("数据挖掘", 8)
        results = trie.prefix_search("数据", limit=3)
        self.assertEqual(len(results), 3)
        self.assertEqual(results[0][0], "数据结构")  # 频率最高


if __name__ == "__main__":
    unittest.main(verbosity=2)
