"""USM 锐化（带阈值的非锐化掩膜）。

盒式模糊通过积分图（summed-area table）完成：构造积分图耗时 O(H*W)，
之后每个像素的局部窗口均值只需四次查表加一次除法，即常数时间。
弱于阈值的高频细节一律不动，避免锐化放大暗部噪声。
仅使用 Python 标准库。
"""

import math


class UsmSharp:
    """带阈值的 USM 锐化器。

    构造参数：
        radius:    盒式模糊半径，必须为正整数（bool 不算整数）。
        amount:    锐化强度，必须为非负有限数。
        threshold: 高频阈值，必须为非负有限数；|高频| 不超过该值的像素保持不动。
    任一构造参数非法均抛 ValueError。
    """

    def __init__(self, radius, amount, threshold):
        """构造"""
        if type(radius) is not int or radius <= 0:
            raise ValueError("radius 必须为正整数")
        if not self._is_nonneg_finite(amount):
            raise ValueError("amount 必须为非负有限数")
        if not self._is_nonneg_finite(threshold):
            raise ValueError("threshold 必须为非负有限数")
        self._radius = radius
        self._amount = float(amount)
        self._threshold = float(threshold)

    @staticmethod
    def _is_nonneg_finite(value):
        """非负有限数校验：bool 被显式排除，NaN/inf/负数均不合法。"""
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        return math.isfinite(value) and value >= 0

    def _prepare(self, image):
        """校验图像并构造积分图与边界索引表。

        校验与积分图构造融合在同一次遍历中完成，避免对二十万像素重复扫描。
        返回 (高, 宽, 积分图, top, bot, left, right)；空图返回高宽为 0。
        积分图 sat 带零边零列：sat[i+1][j+1] 为原图 [0..i]x[0..j] 的像素和。
        像素越界、NaN、inf、非数值或行列不齐均抛 ValueError。
        """
        try:
            height = len(image)
        except TypeError as exc:
            raise ValueError("image 必须是二维像素矩阵") from exc
        if height == 0:
            return 0, 0, None, None, None, None, None
        try:
            width = len(image[0])
        except TypeError as exc:
            raise ValueError("image 必须是二维像素矩阵") from exc
        if width == 0:
            raise ValueError("图像宽度必须为正整数")

        radius = self._radius
        sat = [[0.0] * (width + 1)]
        try:
            for i in range(height):
                row = image[i]
                if len(row) != width:
                    raise ValueError("图像必须是行列对齐的矩形矩阵")
                prev = sat[i]
                sat_row = [0.0] * (width + 1)
                running = 0.0
                for j in range(width):
                    value = row[j]
                    # NaN 使任一比较为 False，inf 超出上界，字符串等非数值抛 TypeError
                    if not (0.0 <= value <= 1.0):
                        raise ValueError("像素必须是 [0,1] 内的有限数，不能越界或为 NaN")
                    running += value
                    sat_row[j + 1] = prev[j + 1] + running
                sat.append(sat_row)
        except TypeError as exc:
            raise ValueError("像素必须为数值类型") from exc

        # 预计算钳位到图像边界的窗口端点，内层循环只做索引不做 min/max
        top = [i - radius if i >= radius else 0 for i in range(height)]
        bot = [
            i + radius + 1 if i + radius + 1 < height else height
            for i in range(height)
        ]
        left = [j - radius if j >= radius else 0 for j in range(width)]
        right = [
            j + radius + 1 if j + radius + 1 < width else width
            for j in range(width)
        ]
        return height, width, sat, top, bot, left, right

    def apply(self, image):
        """返回锐化结果，结构与输入一致（list of list of float）。

        out = pixel + amount * high，且仅当 |high| > threshold 时生效；
        弱于阈值的细节一律保持原值。每个像素只做积分图常数次查表。
        """
        height, width, sat, top, bot, left, right = self._prepare(image)
        if height == 0:
            return []
        amount = self._amount
        threshold = self._threshold
        result = []
        for i in range(height):
            t = top[i]
            b = bot[i]
            win_h = b - t
            sat_top = sat[t]
            sat_bot = sat[b]
            src = image[i]
            out_row = [0.0] * width
            for j in range(width):
                l = left[j]
                r = right[j]
                # 积分图四角查表：窗口内像素和 / 窗口像素数 = 盒式模糊均值
                window_sum = (
                    sat_bot[r] - sat_top[r] - sat_bot[l] + sat_top[l]
                )
                blur = window_sum / (win_h * (r - l))
                high = src[j] - blur
                if threshold == 0.0 or abs(high) > threshold:
                    out_row[j] = src[j] + amount * high
                else:
                    out_row[j] = src[j]
            result.append(out_row)
        return result

    def mask(self, image):
        """返回高频掩码：通过阈值门控的高频残差，其余位置为 0.0。"""
        height, width, sat, top, bot, left, right = self._prepare(image)
        if height == 0:
            return []
        threshold = self._threshold
        result = []
        for i in range(height):
            t = top[i]
            b = bot[i]
            win_h = b - t
            sat_top = sat[t]
            sat_bot = sat[b]
            src = image[i]
            out_row = [0.0] * width
            for j in range(width):
                l = left[j]
                r = right[j]
                window_sum = (
                    sat_bot[r] - sat_top[r] - sat_bot[l] + sat_top[l]
                )
                blur = window_sum / (win_h * (r - l))
                high = src[j] - blur
                if threshold == 0.0 or abs(high) > threshold:
                    out_row[j] = high
            result.append(out_row)
        return result

    def gain(self):
        """返回锐化强度（float）。"""
        return float(self._amount)

    def clamped(self, image):
        """判断全部像素是否都落在 [0,1]。

        NaN/inf/非数值/行列不齐等非法输入抛 ValueError；
        有限但越界的像素不抛异常，而是返回 False；全部在界内返回 True。
        空图视为满足条件，返回 True。
        """
        try:
            height = len(image)
        except TypeError as exc:
            raise ValueError("image 必须是二维像素矩阵") from exc
        if height == 0:
            return True
        try:
            width = len(image[0])
        except TypeError as exc:
            raise ValueError("image 必须是二维像素矩阵") from exc
        if width == 0:
            raise ValueError("图像宽度必须为正整数")
        in_range = True
        for row in image:
            if len(row) != width:
                raise ValueError("图像必须是行列对齐的矩形矩阵")
            for value in row:
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise ValueError("像素必须为数值类型")
                number = float(value)
                if math.isnan(number) or math.isinf(number):
                    raise ValueError("像素不能为 NaN 或无穷大")
                if number < 0.0 or number > 1.0:
                    in_range = False
        return in_range
