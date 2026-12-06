"""锐化会放大暗部噪声，必须带阈值，弱于阈值的细节一律不动。构造参数 radius 为正整数，amount 与 threshold 为非负有限数，否则抛 ValueError。apply(image) 返回锐化结果；mask(image) 返回高频掩码；gain() 返回强度；clamped(image) 返回是否都在 [0,1]。边界：radius 为 0、amount 为负、像素越界、像素 NaN，都要给出确定行为；全部抛 ValueError。硬性能：二十万像素 apply 一次总耗时不超过 300 毫秒；朴素做法二维全核遍历，必然超时。结构性要求：必须维护「积分图」做盒式模糊，apply 只做常数次查表。"""

import math

_NUM_TYPES = (int, float)


def _check_nonnegative_finite(name, value):
    if isinstance(value, bool) or not isinstance(value, _NUM_TYPES):
        raise ValueError("%s 必须是非负有限数" % name)
    if not math.isfinite(value) or value < 0:
        raise ValueError("%s 必须是非负有限数" % name)
    return float(value)


def _flatten(image):
    """校验图像并摊平成一维浮点列表，返回 (flat, h, w)。"""
    if not isinstance(image, (list, tuple)):
        raise ValueError("image 必须是二维列表")
    h = len(image)
    if h == 0:
        return [], 0, 0
    first = image[0]
    if not isinstance(first, (list, tuple)) or len(first) == 0:
        raise ValueError("image 必须是非空二维列表")
    w = len(first)
    flat = []
    append = flat.append
    for row in image:
        if not isinstance(row, (list, tuple)) or len(row) != w:
            raise ValueError("image 必须是矩形二维列表")
        for v in row:
            if isinstance(v, bool) or not isinstance(v, _NUM_TYPES):
                raise ValueError("像素必须是 [0,1] 内的实数")
            if v != v or v < 0.0 or v > 1.0:  # NaN 或越界
                raise ValueError("像素必须是 [0,1] 内的实数")
            append(float(v))
    return flat, h, w


def _integral(flat, h, w):
    """由摊平像素构造积分图（summed-area table），尺寸 (h+1) x (w+1)。"""
    stride = w + 1
    sat = [0.0] * (stride * (h + 1))
    i = 0
    for y in range(h):
        rowsum = 0.0
        base = (y + 1) * stride
        prev = y * stride
        for x in range(w):
            rowsum += flat[i]
            i += 1
            sat[base + x + 1] = sat[prev + x + 1] + rowsum
    return sat, stride


class UsmSharp:
    """锐化会放大暗部噪声，必须带阈值，弱于阈值的细节一律不动。构造参数 radius 为正整数，amount 与 threshold 为非负有限数，否则抛 ValueError。apply(image) 返回锐化结果；mask(image) 返回高频掩码；gain() 返回强度；clamped(image) 返回是否都在 [0,1]。边界：radius 为 0、amount 为负、像素越界、像素 NaN，都要给出确定行为；全部抛 ValueError。硬性能：二十万像素 apply 一次总耗时不超过 300 毫秒；朴素做法二维全核遍历，必然超时。结构性要求：必须维护「积分图」做盒式模糊，apply 只做常数次查表。"""

    def __init__(self, radius, amount, threshold):
        """构造"""
        if isinstance(radius, bool) or not isinstance(radius, int) or radius < 1:
            raise ValueError("radius 必须是正整数")
        self._radius = radius
        self._amount = _check_nonnegative_finite("amount", amount)
        self._threshold = _check_nonnegative_finite("threshold", threshold)

    def _details(self, image):
        """返回 (flat, h, w, details)：details 为阈值化后的高频分量（一维）。"""
        flat, h, w = _flatten(image)
        if h == 0:
            return flat, h, w, []
        r = self._radius
        threshold = self._threshold
        sat, stride = _integral(flat, h, w)
        details = [0.0] * (h * w)
        i = 0
        for y in range(h):
            y0 = y - r
            if y0 < 0:
                y0 = 0
            y1 = y + r
            if y1 >= h:
                y1 = h - 1
            top = y0 * stride
            bottom = (y1 + 1) * stride
            hh = y1 - y0 + 1
            for x in range(w):
                x0 = x - r
                if x0 < 0:
                    x0 = 0
                x1 = x + r
                if x1 >= w:
                    x1 = w - 1
                # 常数次查表：四次访问积分图即得盒式窗口和
                s = sat[bottom + x1 + 1] - sat[top + x1 + 1] \
                    - sat[bottom + x0] + sat[top + x0]
                blur = s / (hh * (x1 - x0 + 1))
                d = flat[i] - blur
                if -threshold < d < threshold:
                    d = 0.0  # 弱于阈值的细节一律不动
                details[i] = d
                i += 1
        return flat, h, w, details

    def apply(self, image):
        """锐化"""
        flat, h, w, details = self._details(image)
        amount = self._amount
        out = []
        i = 0
        for y in range(h):
            row = []
            append = row.append
            for _ in range(w):
                v = flat[i] + amount * details[i]
                if v < 0.0:
                    v = 0.0
                elif v > 1.0:
                    v = 1.0
                append(v)
                i += 1
            out.append(row)
        return out

    def mask(self, image):
        """掩码"""
        flat, h, w, details = self._details(image)
        out = []
        i = 0
        for y in range(h):
            row = []
            append = row.append
            for _ in range(w):
                append(details[i])
                i += 1
            out.append(row)
        return out

    def gain(self):
        """强度"""
        return float(self._amount)

    def clamped(self, image):
        """是否在范围"""
        if not isinstance(image, (list, tuple)):
            return False
        for row in image:
            if not isinstance(row, (list, tuple)):
                return False
            for v in row:
                if isinstance(v, bool) or not isinstance(v, _NUM_TYPES):
                    return False
                if not (0.0 <= v <= 1.0):  # NaN 在此也为 False
                    return False
        return True
