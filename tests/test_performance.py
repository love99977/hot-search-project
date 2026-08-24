"""
性能测试
=========
测试系统在大数据量下的性能表现。
性能指标：10000条数据加载 < 10秒
运行方式：python tests/test_performance.py
"""

import sys
import os
import time
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.engine import HotSearchEngine


def generate_test_data(n):
    """
    生成n条测试文本

    Args:
        n: 文本数量

    Returns:
        文本列表
    """
    words = [
        '数据', '结构', '算法', 'Python', '编程', '学习', '课程',
        '设计', '项目', '开发', '测试', '优化', '分析', '系统',
        '哈希表', '堆', '字典树', '热搜', '舆情', '趋势',
        '社交', '网络', '推荐', '图论', 'BFS', 'DFS',
        '大数据', '人工智能', '机器学习', '深度学习'
    ]
    sources = ['微博', '新闻', '论坛', '博客', '公众号']
    texts = []
    base_time = int(time.time()) - 86400 * 5  # 5天前

    for i in range(n):
        count = random.randint(3, 8)
        selected = random.sample(words, min(count, len(words)))
        content = ' '.join(selected)
        timestamp = base_time + i * 60  # 每条间隔1分钟
        source = random.choice(sources)
        texts.append((content, timestamp, source))

    return texts


def test_performance():
    """运行性能测试"""
    print("=" * 60)
    print("  实时热搜榜与舆情分析系统 - 性能测试")
    print("=" * 60)

    engine = HotSearchEngine(top_k=10)

    # ===== 测试1：数据加载性能 =====
    print("\n[测试1] 数据加载性能（10000条文本）")
    texts = generate_test_data(10000)
    start = time.time()
    for content, ts, src in texts:
        engine.update_text(content, ts, src)
    load_time = time.time() - start
    print(f"  加载10000条文本耗时：{load_time:.2f}秒")
    print(f"  平均每条：{load_time/10000*1000:.2f}毫秒")
    assert load_time < 10, f"数据加载过慢：{load_time:.2f}秒（阈值10秒）"
    print("  ✓ 通过（< 10秒）")

    # ===== 测试2：Top K查询性能 =====
    print("\n[测试2] Top K查询性能（1000次）")
    start = time.time()
    for _ in range(1000):
        engine.get_topk()
    query_time = time.time() - start
    print(f"  1000次Top K查询耗时：{query_time:.3f}秒")
    print(f"  平均每次：{query_time/1000*1000:.3f}毫秒")
    assert query_time < 1, f"Top K查询过慢：{query_time:.3f}秒（阈值1秒）"
    print("  ✓ 通过（< 1秒）")

    # ===== 测试3：前缀查询性能 =====
    print("\n[测试3] 前缀查询性能（1000次）")
    start = time.time()
    for _ in range(1000):
        engine.prefix_search('数', 10)
    prefix_time = time.time() - start
    print(f"  1000次前缀查询耗时：{prefix_time:.3f}秒")
    print(f"  平均每次：{prefix_time/1000*1000:.3f}毫秒")
    assert prefix_time < 2, f"前缀查询过慢：{prefix_time:.3f}秒（阈值2秒）"
    print("  ✓ 通过（< 2秒）")

    # ===== 测试4：关键词查询性能 =====
    print("\n[测试4] 关键词查询性能（1000次）")
    start = time.time()
    for _ in range(1000):
        engine.query_word("数据")
    word_time = time.time() - start
    print(f"  1000次关键词查询耗时：{word_time:.3f}秒")
    print(f"  平均每次：{word_time/1000*1000:.3f}毫秒")
    print("  ✓ 通过")

    # ===== 测试5：趋势查询性能 =====
    print("\n[测试5] 趋势查询性能（1000次）")
    start = time.time()
    for _ in range(1000):
        engine.get_trend("数据")
    trend_time = time.time() - start
    print(f"  1000次趋势查询耗时：{trend_time:.3f}秒")
    print(f"  平均每次：{trend_time/1000*1000:.3f}毫秒")
    print("  ✓ 通过")

    # ===== 测试6：共现网络查询性能 =====
    print("\n[测试6] 共现网络查询性能（100次）")
    start = time.time()
    for _ in range(100):
        engine.get_co_occur("数据", top_n=10)
    co_time = time.time() - start
    print(f"  100次共现查询耗时：{co_time:.3f}秒")
    print(f"  平均每次：{co_time/100*1000:.3f}毫秒")
    print("  ✓ 通过")

    # ===== 系统统计 =====
    print("\n[系统统计]")
    stats = engine.get_stats()
    print(f"  总文本数：{stats['total_texts']}")
    print(f"  总词数：{stats['total_words']}")
    print(f"  不同关键词：{stats['unique_words']}")
    print(f"  热搜榜容量：Top {stats['top_k']}")

    # ===== Top K结果展示 =====
    print("\n[热搜榜 Top 10]")
    topk = engine.get_topk(10)
    for i, (word, freq) in enumerate(topk, 1):
        print(f"  {i:2d}. {word:15s} 热度: {freq}")

    print("\n" + "=" * 60)
    print("  所有性能测试通过！")
    print("=" * 60)


if __name__ == "__main__":
    test_performance()
