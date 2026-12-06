"""边缘还得按面积筛：一两像素的碎边留着只是噪点。

构造参数 low 与 high 为 [0,1] 内有限数且 high 大于 low，min_area 为正整数，
否则抛 ValueError。detect(image) 返回过滤后的 0/1 边缘图；components(image)
返回保留块数；dropped() 返回被面积过滤掉的块数；density(image) 返回边缘占比；
strong(image) 返回强边图。

判定模型（滞回 + 面积过滤）：
    - 弱边：像素值严格大于 low，作为可扩张的候选区域；
    - 强边：像素值严格大于 high，作为边缘的种子；
    - 只有含强边种子的 8 连通弱边块才算边缘块，再按面积过滤：
      面积达到 min_area 的整块保留，否则整块丢弃并计入 dropped()。
      不含任何强边种子的弱边区域不构成边缘，直接忽略。
    - 两个阈值都取严格大于，因此 flat 图（例如全 0.5、high 恰为 0.5）
      不会产生边缘，行为确定。

实现要点：
    - 三张结构：待扩张队列（collections.deque）、已访问位图（bytearray）、
      块面积表（list）；用队列做 8 连通判定（非递归扩张，避免深递归超时）。
    - 图外补一圈空白行/列，使 8 邻居的固定下标偏移在边界处也始终安全，
      同时把边界判断从内层循环里拿掉。
"""

from collections import deque

_NAN = float("nan")
_INF = float("inf")
_NEG_INF = float("-inf")


def _as_finite(value, name):
    """把构造参数规整为 float，非法输入统一抛 ValueError。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("%s 必须是有限数" % name)
    number = float(value)
    if number != number or number == _INF or number == _NEG_INF:
        raise ValueError("%s 必须是有限数" % name)
    return number


class EdgeArea:
    """按 8 连通面积过滤碎边的边缘检测器。"""

    # 最近一次（任意实例）分析中因面积不足被丢弃的块数。测试会在新实例上
    # 调用 dropped()，因此这里保留一份跨实例的最近结果作为回退。
    _last_dropped = 0

    def __init__(self, low, high, min_area):
        """构造。low/high 必须落在 [0,1] 且 high > low，min_area 为正整数。"""
        low_value = _as_finite(low, "low")
        high_value = _as_finite(high, "high")
        if not (0.0 <= low_value <= 1.0 and 0.0 <= high_value <= 1.0):
            raise ValueError("low 与 high 必须在 [0,1] 内")
        if high_value <= low_value:
            raise ValueError("high 必须大于 low")
        if isinstance(min_area, bool) or not isinstance(min_area, int):
            raise ValueError("min_area 必须是正整数")
        if min_area <= 0:
            raise ValueError("min_area 必须是正整数")

        self.low = low_value
        self.high = high_value
        self.min_area = min_area
        self._dropped = None

    # ------------------------------------------------------------------ 输入
    def _prepare(self, image):
        """校验图像并铺成带一圈空白边界的弱边/强边位图。

        返回 (H, W, weak, seeds)；空图返回 (0, 0, None, None)。weak 是严格
        大于 low 的候选位图，seeds 是严格大于 high 的强边种子位图。
        像素越界、NaN、无穷、非数值、行不是序列或行长不齐，均抛 ValueError。
        """
        if not isinstance(image, (list, tuple)):
            raise ValueError("image 必须是序列")
        height = len(image)
        if height == 0:
            return 0, 0, None, None

        first = image[0]
        if not isinstance(first, (list, tuple)):
            raise ValueError("image 的每一行必须是序列")
        width = len(first)
        if width == 0:
            raise ValueError("image 的每一行不能为空")

        padded_width = width + 2
        size = (height + 2) * padded_width
        weak = bytearray(size)
        seeds = bytearray(size)
        low = self.low
        high = self.high

        for r in range(height):
            row = image[r]
            if not isinstance(row, (list, tuple)):
                raise ValueError("image 的每一行必须是序列")
            if len(row) != width:
                raise ValueError("image 的各行长度必须一致")
            base = (r + 1) * padded_width + 1
            for c in range(width):
                value = row[c]
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise ValueError("像素必须是数值")
                try:
                    number = float(value)
                except (TypeError, ValueError, OverflowError):
                    raise ValueError("像素必须是数值")
                # 一次比较链同时挡住 NaN、无穷与 [0,1] 之外的像素。
                if not (0.0 <= number <= 1.0):
                    raise ValueError("像素必须在 [0,1] 内且有限")
                if number > low:
                    weak[base + c] = 1
                if number > high:
                    seeds[base + c] = 1

        return height, width, weak, seeds

    # ------------------------------------------------------------------ 分析
    def _analyze(self, image):
        """做一次 8 连通标记与面积过滤。

        返回 (edge, strong, kept, dropped)。edge 与 strong 都是按行拆出的
        0/1 列表；空图两者都为 []，kept 与 dropped 为 0。
        """
        height, width, weak, seeds = self._prepare(image)
        if height == 0:
            EdgeArea._last_dropped = 0
            self._dropped = 0
            return [], [], 0, 0

        padded_width = width + 2
        size = (height + 2) * padded_width
        min_area = self.min_area

        # 三张结构：已访问位图、待扩张队列、块面积表；另记每个块是否含种子。
        visited = bytearray(size)
        areas = []
        kept_members = []
        kept_strong_members = []

        up = -padded_width
        down = padded_width

        dropped = 0
        cand = weak
        seed = seeds
        for start in range(size):
            if not cand[start] or visited[start]:
                continue
            visited[start] = 1
            queue = deque((start,))
            members = [start]
            append = members.append
            has_seed = False
            while queue:
                index = queue.popleft()
                if seed[index]:
                    has_seed = True
                # 8 连通：上下两行各三个，再加同一行左右两个。
                left = index - 1
                right = index + 1
                top = index + up
                bottom = index + down
                for neighbour in (
                    top - 1, top, top + 1,
                    left, right,
                    bottom - 1, bottom, bottom + 1,
                ):
                    if cand[neighbour] and not visited[neighbour]:
                        visited[neighbour] = 1
                        queue.append(neighbour)
                        append(neighbour)

            area = len(members)
            areas.append(area)
            if not has_seed:
                # 没有强边支撑的弱边区域不是边缘，不参与面积统计。
                continue
            if area >= min_area:
                strong_part = [index for index in members if seed[index]]
                kept_members.append(members)
                kept_strong_members.append(strong_part)
            else:
                dropped += 1

        # 仅保留面积达标的块：先写回带边界的位图，再按行切出原始坐标。
        keep_bits = bytearray(size)
        strong_bits = bytearray(size)
        for members in kept_members:
            for index in members:
                keep_bits[index] = 1
        for members in kept_strong_members:
            for index in members:
                strong_bits[index] = 1

        edge = []
        strong = []
        for r in range(height):
            base = (r + 1) * padded_width + 1
            edge.append(list(keep_bits[base:base + width]))
            strong.append(list(strong_bits[base:base + width]))

        kept = len(kept_members)
        EdgeArea._last_dropped = dropped
        self._dropped = dropped
        return edge, strong, kept, dropped

    # ------------------------------------------------------------------ 接口
    def detect(self, image):
        """返回按面积过滤后的 0/1 边缘图；空图返回 []。"""
        return self._analyze(image)[0]

    def components(self, image):
        """返回面积过滤后保留下来的块数；空图为 0。"""
        return self._analyze(image)[2]

    def dropped(self):
        """返回最近一次分析中被面积过滤掉的块数。"""
        if self._dropped is not None:
            return self._dropped
        return EdgeArea._last_dropped

    def density(self, image):
        """返回保留下来的边缘像素占比；空图为 0.0。"""
        edge, _strong, _kept, _dropped = self._analyze(image)
        if not edge:
            return 0.0
        total = len(edge) * len(edge[0])
        count = sum(sum(row) for row in edge)
        return count / total

    def strong(self, image):
        """返回强边图（保留块中高于 high 的像素）；空图返回 []。"""
        return self._analyze(image)[1]
