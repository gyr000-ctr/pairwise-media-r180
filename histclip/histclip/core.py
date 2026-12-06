"""分块直方图裁剪（histclip）——仅使用 Python 标准库。

算法与结构
----------
* 图像按 ``tiles x tiles`` 的算术网格分块（行列下标用
  ``r * tiles // height``、``c * tiles // width`` 定位，tiles 大于
  图像尺寸时也不会越界）。
* 构造时即分配并持久维护 ``tiles * tiles`` 个长度 :data:`NBINS` 的
  「每块直方图缓冲」``self._tile_hists``；每次统计把缓冲清零后，对全部
  像素**只做单趟遍历**，边校验边按所属块累加，绝不每块重扫整图。
* ``histogram`` 把各块缓冲池化为全局直方图返回。
* ``clip`` 先逐块按 ``limit`` 封顶，再池化并对返回直方图做一次逐箱封顶，
  保证返回值每个箱都不超过 ``limit``（多块同箱叠加后仍可能超限）。
  计数守恒由账面对账保证：
  ``sum(clip(image)) + excess() == 像素总数``，其中
  ``excess()`` 就是被裁掉的计数总量（浮点）。
* ``apply`` 复用每块裁剪后的直方图构建 CDF 查找表，逐像素按所属块映射，
  输出形状与输入一致、取值落在 ``[0, 1]`` 的增强图；空图返回 ``[]``。

边界行为
--------
构造参数 ``tiles`` 必须是正整数、``limit`` 必须是正的有限数，否则抛
``ValueError``；像素必须是 ``[0, 1]`` 内的有限数值，越界、NaN、Inf、
非数值或非矩形图像一律抛 ``ValueError``。
"""

import math

NBINS = 256
"""直方图箱数：把 ``[0, 1]`` 归一化像素线性量化到 256 个灰度级。"""

_EPS = 1e-12


class HistClip:
    """分块直方图裁剪器。

    Parameters
    ----------
    tiles:
        每个图像维度上的分块数，实际块网格为 ``tiles x tiles``；必须是
        正整数（``bool`` 虽是 ``int`` 子类，语义上不算整数）。
    limit:
        每个直方图箱允许的最大计数；必须是正的有限数。
    """

    def __init__(self, tiles, limit):
        if isinstance(tiles, bool) or not isinstance(tiles, int) or tiles <= 0:
            raise ValueError("tiles 必须是正整数，收到 %r" % (tiles,))

        if isinstance(limit, bool) or not isinstance(limit, (int, float)):
            raise ValueError("limit 必须是正有限数，收到 %r" % (limit,))
        limit_f = float(limit)
        if not math.isfinite(limit_f) or limit_f <= 0.0:
            raise ValueError("limit 必须是正有限数，收到 %r" % (limit,))

        self.tiles = tiles
        self.limit = limit_f

        # 结构性要求：持久维护「每块直方图缓冲」。统计阶段单趟填充、复用，
        # 避免朴素做法里每块都重扫一遍整图（O(tiles^2 * H * W)）。
        self._tile_hists = [[0] * NBINS for _ in range(tiles * tiles)]

        # 最近一次 clip 的裁剪总量；未调用 clip 时为 0.0。
        self._excess = 0.0

    # ------------------------------------------------------------------ #
    # 内部：唯一的像素遍历入口——单趟完成校验与每块直方图统计
    # ------------------------------------------------------------------ #
    def _collect(self, image):
        """单趟遍历 ``image``，重置并填充每块直方图缓冲。

        Returns
        -------
        tuple(int, int)
            ``(height, width)``；空图对应 ``(0, 0)`` 或 ``(height, 0)``。
        """
        if not isinstance(image, list):
            raise ValueError("image 必须是由行组成的列表，收到 %r" % type(image))

        buffers = self._tile_hists
        for buf in buffers:
            for b in range(NBINS):
                buf[b] = 0

        height = len(image)
        if height == 0:
            return 0, 0

        first_row = image[0]
        if not isinstance(first_row, list):
            raise ValueError("image 的每一行必须是像素列表")
        width = len(first_row)
        if width == 0:
            # 存在空行：没有像素可统计，缓冲保持全零，形状信息照常返回。
            return height, 0

        tiles = self.tiles
        # 列 -> 块列的算术映射预计算，热路径里不再做除法。
        col_tile = [c * tiles // width for c in range(width)]
        last_bin = NBINS - 1

        for r in range(height):
            row = image[r]
            if not isinstance(row, list) or len(row) != width:
                raise ValueError("image 必须是等宽的矩形像素列表")
            tile_row = r * tiles // height
            tile_base = tile_row * tiles

            for c in range(width):
                x = row[c]
                # 只接受数值像素（bool 是 int 子类，按 0/1 处理）；
                # 字符串、列表等确定性地拒绝。
                if not isinstance(x, (int, float)):
                    raise ValueError("像素必须是 [0, 1] 内的数值，收到 %r" % (x,))
                # NaN 与自身不等；Inf / 越界由区间判断捕获。
                if x != x or x < 0.0 or x > 1.0:
                    raise ValueError(
                        "像素必须位于 [0, 1] 且不能为 NaN/Inf，收到 %r" % (x,)
                    )

                b = int(x * NBINS)
                if b > last_bin:  # x == 1.0 时 int(256.0) == 256，折到末箱
                    b = last_bin
                buffers[tile_base + col_tile[c]][b] += 1

        return height, width

    def _pool(self):
        """把每块直方图缓冲池化为全局直方图（返回新的 int 列表）。"""
        hist = [0] * NBINS
        for buf in self._tile_hists:
            for b in range(NBINS):
                hist[b] += buf[b]
        return hist

    def _clipped_tiles(self):
        """对每块缓冲按 ``limit`` 逐箱封顶，返回裁剪后的块直方图（float）。"""
        limit = self.limit
        result = []
        for buf in self._tile_hists:
            clipped = [0.0] * NBINS
            for b in range(NBINS):
                count = buf[b]
                clipped[b] = limit if count > limit else float(count)
            result.append(clipped)
        return result

    # ------------------------------------------------------------------ #
    # 对外接口
    # ------------------------------------------------------------------ #
    def histogram(self, image):
        """返回图像的全局直方图。

        长度固定为 :data:`NBINS`（256），各箱为整数计数，且
        ``sum(histogram(image)) == 像素总数``。
        """
        self._collect(image)
        return self._pool()

    def clip(self, image):
        """返回裁剪后的直方图（长度 256 的 float 列表）。

        流程：单趟统计每块直方图 → 逐块按 ``limit`` 封顶 → 池化 →
        对返回直方图逐箱再封顶，确保 ``all(v <= limit)``。

        计数守恒：``excess()`` 记录输入计数与返回直方图总量之差，即
        ``sum(clip(image)) + excess() == 像素总数``。
        """
        height, width = self._collect(image)
        total_pixels = height * width

        pooled = [0.0] * NBINS
        for clipped_tile in self._clipped_tiles():
            for b in range(NBINS):
                pooled[b] += clipped_tile[b]

        limit = self.limit
        final = [0.0] * NBINS
        kept = 0.0
        for b in range(NBINS):
            value = pooled[b]
            if value > limit:
                value = limit
            final[b] = value
            kept += value

        excess = float(total_pixels) - kept
        if excess < 0.0 and excess > -_EPS:
            excess = 0.0
        self._excess = max(0.0, excess)
        return final

    def excess(self):
        """返回最近一次 :meth:`clip` 的裁剪总量（float，非负）。

        未调用过 ``clip``（或上一次处理的是空图）时返回 ``0.0``。
        """
        return float(self._excess)

    def apply(self, image):
        """返回分块直方图均衡增强后的图像。

        为每个块用其裁剪后直方图构建 CDF 查找表，像素按所属块查表映射；
        输出与输入同形同序，所有值在 ``[0, 1]`` 内。空图返回 ``[]``。
        """
        height, width = self._collect(image)
        if height == 0:
            return []

        tiles = self.tiles
        luts = []
        for clipped_tile in self._clipped_tiles():
            total = 0.0
            for value in clipped_tile:
                total += value
            lut = [0.0] * NBINS
            if total > 0.0:
                acc = 0.0
                for b in range(NBINS):
                    acc += clipped_tile[b]
                    lut[b] = acc / total
                lut[-1] = 1.0  # 消除浮点累积误差，保证高端端点为 1
            luts.append(lut)

        last_bin = NBINS - 1
        output = []
        for r in range(height):
            row = image[r]
            tile_row = r * tiles // height
            out_row = [0.0] * width
            for c in range(width):
                x = row[c]
                b = int(x * NBINS)
                if b > last_bin:
                    b = last_bin
                tile_col = c * tiles // width
                value = luts[tile_row * tiles + tile_col][b]
                if value < 0.0:
                    value = 0.0
                elif value > 1.0:
                    value = 1.0
                out_row[c] = value
            output.append(out_row)
        return output
