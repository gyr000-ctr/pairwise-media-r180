"""分块直方图裁剪（CLAHE-lite），仅使用 Python 标准库。

设计要点：
- 图像被划分为 ``tiles x tiles`` 个块，构造时即持久维护「每块直方图缓冲」，
  统计阶段对全部像素只做单趟遍历，按行列算术定位所属块并累加，杜绝每块重扫整图。
- 每块直方图先按 ``limit`` 裁剪，再把裁剪量迭代均摊回未满的箱（计数守恒）；
  确实无处安放的残量保留在账上。
- 池化后的直方图再以 ``limit`` 全局封顶，保证返回值逐箱不越限。
- 恒等式：``sum(clip(image)) + excess() == 像素总数``，计数不丢失。
"""

import math

NBINS = 256
_EPS = 1e-12


class HistClip:
    """分块直方图裁剪器。"""

    def __init__(self, tiles, limit):
        # tiles 必须是正整数（bool 虽为 int 子类，但语义上不是整数，拒绝）
        if type(tiles) is not int or tiles <= 0:
            raise ValueError("tiles 必须为正整数，得到 %r" % (tiles,))
        if isinstance(limit, bool) or not isinstance(limit, (int, float)):
            raise ValueError("limit 必须为正有限数，得到 %r" % (limit,))
        limit = float(limit)
        if not math.isfinite(limit) or limit <= 0.0:
            raise ValueError("limit 必须为正有限数，得到 %r" % (limit,))

        self.tiles = tiles
        self.limit = limit

        nbuf = tiles * tiles
        # 结构性要求：持久维护每块直方图缓冲，统计时单趟填充复用
        self._buffers = [[0] * NBINS for _ in range(nbuf)]
        self._clipped = [[0.0] * NBINS for _ in range(nbuf)]
        self._hist = [0.0] * NBINS
        self._clip = [0.0] * NBINS
        self._excess = 0.0

    # ------------------------------------------------------------------ #
    # 内部：单趟遍历构建每块直方图缓冲
    # ------------------------------------------------------------------ #
    def _build(self, image):
        if not isinstance(image, list):
            raise ValueError("image 必须是由行组成的列表")

        tiles = self.tiles
        buffers = self._buffers
        for buf in buffers:
            for i in range(NBINS):
                buf[i] = 0

        height = len(image)
        if height == 0:
            return 0, 0

        first = image[0]
        if not isinstance(first, list):
            raise ValueError("image 的每一行必须是像素列表")
        width = len(first)
        if width == 0:
            return height, 0

        # 预计算列 -> 块列，以及每行对应的块缓冲引用，压缩热路径开销
        col_tile = [c * tiles // width for c in range(width)]
        scale = float(NBINS)
        last_bin = NBINS - 1

        try:
            for r, row in enumerate(image):
                if not isinstance(row, list) or len(row) != width:
                    raise ValueError("image 必须是等宽矩形像素列表")
                tr = r * tiles // height
                row_bufs = [buffers[tr * tiles + col_tile[c]]
                            for c in range(width)]
                for c in range(width):
                    x = row[c]
                    # NaN 自身不等；越界（含 inf）统一拒绝
                    if x != x or x < 0.0 or x > 1.0:
                        raise ValueError(
                            "像素必须位于 [0, 1] 且不能为 NaN，得到 %r" % (x,))
                    b = int(x * scale)
                    if b >= NBINS:
                        b = last_bin
                    row_bufs[c][b] += 1
        except TypeError as exc:
            # 非数值像素等意外类型：给出确定的 ValueError
            raise ValueError("像素必须是 [0, 1] 内的数值") from exc

        return height, width

    def _pool(self):
        """把每块缓冲池化为全局直方图。"""
        hist = [0.0] * NBINS
        for buf in self._buffers:
            for b in range(NBINS):
                hist[b] += buf[b]
        return hist

    def _clip_buffer(self, hist):
        """单块直方图裁剪 + 迭代再分配，返回 (裁剪后直方图, 未安置残量)。"""
        limit = self.limit
        out = [0.0] * NBINS
        excess = 0.0
        for b in range(NBINS):
            v = hist[b]
            if v > limit:
                out[b] = limit
                excess += v - limit
            else:
                out[b] = float(v)

        # 把裁剪量均摊回各箱；已满的箱拒收，残量进入下一轮，直到无处可放
        for _ in range(NBINS):
            if excess <= _EPS:
                break
            share = excess / NBINS
            residual = 0.0
            placed = 0.0
            for b in range(NBINS):
                room = limit - out[b]
                if room <= 0.0:
                    residual += share
                elif share >= room:
                    out[b] = limit
                    residual += share - room
                    placed += room
                else:
                    out[b] += share
                    placed += share
            excess = residual
            if placed <= _EPS:
                break
        return out, excess

    # ------------------------------------------------------------------ #
    # 对外接口
    # ------------------------------------------------------------------ #
    def histogram(self, image):
        """返回全局直方图（各块缓冲单趟统计后池化），长度固定为 256。"""
        self._build(image)
        hist = self._pool()
        self._hist = hist
        return hist

    def clip(self, image):
        """返回裁剪后直方图；逐箱不超过 limit，计数与 excess 严格对账。"""
        self._build(image)
        raw = self._pool()

        pooled = [0.0] * NBINS
        for ti, buf in enumerate(self._buffers):
            clipped, _residual = self._clip_buffer(buf)
            self._clipped[ti] = clipped
            for b in range(NBINS):
                pooled[b] += clipped[b]

        # 池化后同箱可能再次超限（多个块的同箱叠加），全局封顶保证契约
        limit = self.limit
        final = [0.0] * NBINS
        for b in range(NBINS):
            v = pooled[b]
            final[b] = limit if v > limit else v

        # 净裁剪量：原始计数 - 保留计数，守恒恒等式据此成立
        excess = float(sum(raw) - sum(final))
        self._excess = max(0.0, excess)
        self._hist = raw
        self._clip = final
        return final

    def excess(self):
        """返回裁剪总量（净移除计数，float）；未调用过 clip 时为 0.0。"""
        return float(self._excess)

    def apply(self, image):
        """基于各块裁剪后直方图的 CDF 查找表做分块增强，空图返回 []。"""
        height, width = self._build(image)
        if height == 0:
            return []

        tiles = self.tiles
        luts = []
        for buf in self._buffers:
            clipped, _residual = self._clip_buffer(buf)
            total = sum(clipped)
            lut = [0.0] * NBINS
            if total > 0.0:
                acc = 0.0
                for b in range(NBINS):
                    acc += clipped[b]
                    lut[b] = acc / total
            luts.append(lut)

        scale = float(NBINS)
        last_bin = NBINS - 1
        out = []
        for r, row in enumerate(image):
            tr = r * tiles // height
            orow = []
            for c in range(width):
                x = row[c]
                b = int(x * scale)
                if b >= NBINS:
                    b = last_bin
                tc = c * tiles // width
                orow.append(luts[tr * tiles + tc][b])
            out.append(orow)
        return out
