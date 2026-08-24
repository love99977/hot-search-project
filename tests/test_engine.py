"""
核心引擎集成测试
=================
测试HotSearchEngine的所有核心功能和扩展功能。
运行方式：python tests/test_engine.py
"""

import unittest
import sys
import os
import time
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.engine import HotSearchEngine


class TestHotSearchEngine(unittest.TestCase):
    """核心引擎测试"""

    def setUp(self):
        """每个测试前初始化引擎"""
        self.engine = HotSearchEngine(top_k=5)

    def test_update_and_query(self):
        """测试文本更新和关键词查询"""
        self.engine.update_text("Python 数据结构 课程设计")
        self.engine.update_text("数据结构 是 编程 基础")
        self.engine.update_text("Python 编程 很有趣")

        result = self.engine.query_word("数据结构")
        self.assertTrue(result['exists'])
        self.assertEqual(result['freq'], 2)

        result = self.engine.query_word("Python")
        self.assertTrue(result['exists'])
        self.assertEqual(result['freq'], 2)

    def test_topk(self):
        """测试Top K热搜榜"""
        self.engine.update_text("数据结构 数据结构 数据结构")
        self.engine.update_text("Python Python")
        self.engine.update_text("算法")
        self.engine.update_text("哈希表")
        self.engine.update_text("堆")

        topk = self.engine.get_topk()
        self.assertTrue(len(topk) <= 5)
        # 数据结构出现3次，应该排第一
        self.assertEqual(topk[0][0], "数据结构")
        self.assertEqual(topk[0][1], 3)

    def test_prefix_search(self):
        """测试前缀自动补全"""
        self.engine.update_text("python编程")
        self.engine.update_text("pytorch深度学习")
        self.engine.update_text("pypi包管理")

        results = self.engine.prefix_search("py", limit=3)
        self.assertEqual(len(results), 3)

    def test_trend(self):
        """测试舆情趋势分析"""
        base_ts = int(time.time())
        self.engine.update_text("数据结构", base_ts)
        self.engine.update_text("数据结构", base_ts + 1800)  # 30分钟后，同一窗口
        self.engine.update_text("数据结构", base_ts + 7200)  # 2小时后，不同窗口

        trend = self.engine.get_trend("数据结构")
        self.assertTrue(len(trend) >= 2)

    def test_stopwords_filter(self):
        """测试停用词过滤"""
        self.engine.update_text("的了是在与或和")
        # 停用词不应被统计
        result = self.engine.query_word("的")
        self.assertFalse(result['exists'])

    def test_tokenize(self):
        """测试分词功能"""
        tokens = self.engine._tokenize("Python 数据结构 课程设计，很有趣！")
        self.assertIn("Python", tokens)
        self.assertIn("数据结构", tokens)
        self.assertIn("课程设计", tokens)
        self.assertNotIn("很", tokens)  # 停用词

    def test_load_csv(self):
        """测试CSV数据加载"""
        # 创建临时CSV文件
        csv_content = "timestamp,source,content\n"
        csv_content += "2026-08-20 10:00:00,微博,Python 数据结构 学习\n"
        csv_content += "2026-08-20 10:05:00,新闻,哈希表 算法 实现\n"

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv',
                                         delete=False, encoding='utf-8') as f:
            f.write(csv_content)
            tmp_path = f.name

        try:
            success = self.engine.load_data(tmp_path)
            self.assertTrue(success)
            self.assertEqual(len(self.engine.texts), 2)
            result = self.engine.query_word("数据结构")
            self.assertTrue(result['exists'])
        finally:
            os.unlink(tmp_path)

    def test_query_nonexist(self):
        """测试查询不存在的词"""
        result = self.engine.query_word("不存在的词")
        self.assertFalse(result['exists'])
        self.assertEqual(result['freq'], 0)
        self.assertEqual(result['samples'], [])

    def test_stats(self):
        """测试系统统计"""
        self.engine.update_text("测试文本一")
        self.engine.update_text("测试文本二")
        stats = self.engine.get_stats()
        self.assertEqual(stats['total_texts'], 2)
        self.assertGreater(stats['total_words'], 0)
        self.assertGreater(stats['unique_words'], 0)

    def test_reset(self):
        """测试重置功能"""
        self.engine.update_text("测试数据")
        self.engine.reset()
        self.assertEqual(len(self.engine.texts), 0)
        self.assertEqual(self.engine.total_words, 0)
        self.assertEqual(self.engine.word_count.size, 0)


class TestExtensionA(unittest.TestCase):
    """扩展功能A：共现网络分析测试"""

    def setUp(self):
        self.engine = HotSearchEngine(top_k=10)

    def test_co_occur(self):
        """测试共现统计"""
        self.engine.update_text("Python 数据结构 算法")
        self.engine.update_text("Python 数据结构 哈希表")
        self.engine.update_text("数据结构 算法 堆")

        # Python和数据结构共现2次
        co = self.engine.get_co_occur("Python", top_n=5)
        co_dict = dict(co)
        self.assertEqual(co_dict.get("数据结构"), 2)

    def test_co_occur_nonexist(self):
        """测试不存在词的共现查询"""
        result = self.engine.get_co_occur("不存在")
        self.assertEqual(result, [])

    def test_co_occur_graph(self):
        """测试共现网络图数据"""
        self.engine.update_text("Python 数据结构 算法")
        self.engine.update_text("Python 哈希表 堆")
        graph = self.engine.get_co_occur_graph(top_words=10, top_edges=20)
        self.assertIn('nodes', graph)
        self.assertIn('edges', graph)
        self.assertGreater(len(graph['nodes']), 0)


class TestExtensionB(unittest.TestCase):
    """扩展功能B：热词突发检测测试"""

    def setUp(self):
        self.engine = HotSearchEngine(top_k=10)

    def test_detect_burst_no_data(self):
        """测试无数据时的突发检测"""
        results = self.engine.detect_burst()
        self.assertEqual(results, [])

    def test_detect_burst_with_data(self):
        """测试有数据时的突发检测（不报错即可）"""
        self.engine.update_text("测试词 测试词 测试词")
        results = self.engine.detect_burst(threshold=1.0, min_freq=1)
        # 结果可能为空或有值，不报错即可
        self.assertIsInstance(results, list)


class TestCountMinSketch(unittest.TestCase):
    """扩展功能C：Count-Min Sketch测试"""

    def test_add_and_estimate(self):
        """测试添加和估计"""
        from src.extensions import CountMinSketch
        cms = CountMinSketch(width=100, depth=5)
        cms.add("hello")
        cms.add("hello")
        cms.add("world")
        # 估计值 >= 真实值（不会低估）
        self.assertGreaterEqual(cms.estimate("hello"), 2)
        self.assertGreaterEqual(cms.estimate("world"), 1)

    def test_memory_usage(self):
        """测试内存使用统计"""
        from src.extensions import CountMinSketch
        cms = CountMinSketch(width=1000, depth=5)
        self.assertEqual(cms.memory_usage(), 5000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
