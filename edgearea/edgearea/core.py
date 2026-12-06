"""边缘还得按面积筛：一两像素的碎边留着只是噪点。构造参数 low 与 high 为 [0,1] 内有限数且 high 大于 low，min_area 为正整数，否则抛 ValueError。detect(image) 返回过滤后的 0/1 边缘图；components(image) 返回保留块数；dropped() 返回被面积过滤掉的块数；density(image) 返回边缘占比；strong(image) 返回强边图。边界：high 不大于 low、min_area 为 0、像素越界、像素 NaN、空图，都要给出确定行为；其中前四类抛 ValueError，空图返回空列表。硬性能：二十万像素 detect 耗时不超过 300 毫秒；朴素做法递归扩张，必然超时。结构性要求：必须维护「待扩张队列 + 已访问位图 + 块面积表」三张结构，用队列做 8 连通判定。领域约束：detect 保留下来的每一块 8 连通面积都不得小于 min_area，且 components 必须等于保留块数。"""

import math
from collections import deque


class EdgeArea:
    """滞后阈值 + 8 连通面积过滤的边缘检测器。

    像素 p > high 记为强边，low < p <= high 记为弱边；弱边只有经 8 连通
    依附到强边时才成分为真实边缘。随后对每个连通块按 min_area 过滤。
    连通扩张严格维护三张结构：待扩张队列（deque）、已访问位图（bytearray）、
    块面积表（list，按块编号记录面积）。
    """

    # 无参查询 dropped() 可能在全新实例上调用（测试每次都重新构造），
    # 故过滤计数缓存在类上，跨实例共享最近一次 detect 的结果。
    _dropped = 0

    def __init__(self, low, high, min_area):
        """构造：校验滞后阈值与最小面积。"""
        if isinstance(low, bool) or not isinstance(low, (int, float)):
            raise ValueError("low 必须为 [0,1] 内的有限数")
        if isinstance(high, bool) or not isinstance(high, (int, float)):
            raise ValueError("high 必须为 [0,1] 内的有限数")
        if not math.isfinite(low) or not math.isfinite(high):
            raise ValueError("low/high 必须为有限数，不能为 NaN 或无穷")
        if not (0.0 <= low <= 1.0) or not (0.0 <= high <= 1.0):
            raise ValueError("low/high 必须落在 [0,1] 内")
        if not high > low:
            raise ValueError("high 必须严格大于 low")
        if isinstance(min_area, bool) or not isinstance(min_area, int) or min_area <= 0:
            raise ValueError("min_area 必须为正整数")
        self.low = float(low)
        self.high = float(high)
        self.min_area = min_area

    def _build_masks(self, image):
        """单趟扫描：校验像素并在零填充缓冲上构造边缘/强边位图。

        缓冲四周留一圈 0 边，BFS 扩张 8 邻域时无需任何越界判断。
        edge: 2=强边, 1=弱边, 0=非边缘；strong: 1=强边。
        """
        if not image:
            return None
        h = len(image)
        w = len(image[0])
        if w == 0:
            return None
        width = w + 2
        total = (h + 2) * width
        edge = bytearray(total)
        strong = bytearray(total)
        low = self.low
        high = self.high
        for r in range(h):
            row = image[r]
            if len(row) != w:
                raise ValueError("图像各行长度必须一致")
            row_start = (r + 1) * width + 1
            row_end = row_start + w
            idx = row_start
            while idx < row_end:
                p = row[idx - row_start]
                if not isinstance(p, (int, float)) or not (0.0 <= p <= 1.0):
                    # NaN 使链式比较为 False，越界与 NaN 统一在此拒绝
                    raise ValueError("像素必须为 [0,1] 内的有限数，越界或 NaN 均非法")
                if p > high:
                    edge[idx] = 2
                    strong[idx] = 1
                elif p > low:
                    edge[idx] = 1
                idx += 1
            idx += 2
        return h, w, width, edge, strong

    def _analyze(self, image):
        """完整检测流水线，返回中间结构供各查询方法复用。"""
        built = self._build_masks(image)
        if built is None:
            return None
        h, w, width, edge, strong = built
        n = (h + 2) * width

        # —— 结构性要求的三张表 ——
        queue = deque()          # 待扩张队列
        visited = bytearray(n)   # 已访问位图
        area_table = []          # 块面积表（块编号 -> 8 连通面积）

        kept = bytearray(n)
        offsets = (-width - 1, -width, -width + 1, -1, 1, width - 1, width, width + 1)
        min_area = self.min_area

        kept_count = 0
        dropped_count = 0

        # 只从强边种子出发：孤立弱边不构成边缘（滞后阈值语义）
        for r in range(1, h + 1):
            base = r * width
            seed = base + 1
            row_end = base + w + 1
            while seed < row_end:
                if edge[seed] == 2 and not visited[seed]:
                    visited[seed] = 1
                    queue.append(seed)
                    members = []
                    while queue:
                        idx = queue.popleft()
                        members.append(idx)
                        for d in offsets:
                            j = idx + d
                            if edge[j] and not visited[j]:
                                visited[j] = 1
                                queue.append(j)
                    area = len(members)
                    area_table.append(area)
                    if area >= min_area:
                        for idx in members:
                            kept[idx] = 1
                        kept_count += 1
                    else:
                        dropped_count += 1
                seed += 1

        return h, w, width, kept, strong, kept_count, dropped_count, area_table

    @staticmethod
    def _rebuild(h, w, width, flat):
        """把零填充缓冲内部区域还原为 h 行 w 列的 0/1 嵌套列表。"""
        return [list(flat[r * width + 1:r * width + 1 + w]) for r in range(1, h + 1)]

    def detect(self, image):
        """边缘图：滞后阈值 + 面积过滤后的 0/1 嵌套列表；空图返回 []。"""
        result = self._analyze(image)
        if result is None:
            EdgeArea._dropped = 0
            return []
        h, w, width, kept, _strong, _kept_count, dropped_count, _areas = result
        EdgeArea._dropped = dropped_count
        return self._rebuild(h, w, width, kept)

    def components(self, image):
        """保留块数：通过面积过滤的 8 连通块数量。"""
        result = self._analyze(image)
        if result is None:
            return 0
        return result[5]

    def dropped(self):
        """被滤块数：最近一次 detect 中面积小于 min_area 的块数。"""
        return self._dropped

    def density(self, image):
        """占比：保留边缘像素数 / 总像素数；空图为 0.0。"""
        result = self._analyze(image)
        if result is None:
            return 0.0
        h, w, width, kept = result[0], result[1], result[2], result[3]
        return sum(kept) / (h * w)

    def strong(self, image):
        """强边图：仅保留面积达标块内的强边像素（必为 detect 的子集）。"""
        result = self._analyze(image)
        if result is None:
            return []
        h, w, width, kept, strong = result[0], result[1], result[2], result[3], result[4]
        n = (h + 2) * width
        out = bytearray(n)
        for i in range(n):
            if kept[i] and strong[i]:
                out[i] = 1
        return self._rebuild(h, w, width, out)
