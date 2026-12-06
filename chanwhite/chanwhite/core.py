"""通道矩阵不能只顾着调色：灰轴必须保住，否则中性色会整体偏。构造参数 matrix 是 3×3 有限数矩阵，否则抛 ValueError。apply(rgb) 返回变换三元组；apply_image(image) 返回整图；invertible() 返回是否可逆；invert(rgb) 返回逆变换；preserves_gray() 返回是否保持灰轴；determinant() 返回行列式。边界：矩阵形状不符、分量 NaN、rgb 越界、空图、奇异矩阵调 invert，都要给出确定行为；其中前三类与奇异矩阵调 invert 抛 ValueError，空图返回空列表。硬性能：二十万像素 apply_image 总耗时不超过 300 毫秒；朴素做法建中间张量，必然超时。结构性要求：必须维护「行主序 9 元组 + 行和向量 + 预计算逆矩阵」三张结构，每像素只做九次乘加。领域约束：只有三行行和都等于 1 时 preserves_gray 才为 True；且此时 apply((v, v, v)) 必须仍为 (v, v, v)。"""

import math


class ChanWhite:
    """3×3 通道矩阵：维护行主序 9 元组、行和向量、预计算逆矩阵三张结构。"""

    def __init__(self, matrix):
        """构造：校验 3×3 有限数矩阵，并预计算三张结构。"""
        # 结构一：行主序 9 元组
        self._coeffs = self._parse_matrix(matrix)
        a, b, c, d, e, f, g, h, i = self._coeffs

        # 结构二：行和向量
        self._row_sums = (a + b + c, d + e + f, g + h + i)

        # 行列式（伴随式求逆复用余子式）。三项展开的绝对值之和给出
        # 浮点舍入量级，据此判定数值奇异：元素相同的行在浮点下只会产生
        # 1e-17 量级的残差而非严格 0，裸判 det == 0 会误判为可逆。
        t1 = a * (e * i - f * h)
        t2 = b * (d * i - f * g)
        t3 = c * (d * h - e * g)
        det = t1 - t2 + t3
        self._det = det
        tol = 32.0 * math.ulp(1.0) * (abs(t1) + abs(t2) + abs(t3))

        # 结构三：预计算逆矩阵（行主序 9 元组），奇异时为 None
        if abs(det) <= tol:
            self._inverse = None
        else:
            self._inverse = (
                (e * i - f * h) / det, (c * h - b * i) / det, (b * f - c * e) / det,
                (f * g - d * i) / det, (a * i - c * g) / det, (c * d - a * f) / det,
                (d * h - e * g) / det, (b * g - a * h) / det, (a * e - b * d) / det,
            )

    @staticmethod
    def _parse_matrix(matrix):
        """校验 matrix 恰为 3×3 有限数矩阵，返回行主序 9 元组，否则 ValueError。"""
        try:
            rows = list(matrix)
        except TypeError as exc:
            raise ValueError("matrix 必须是 3×3 的有限数矩阵") from exc
        if len(rows) != 3:
            raise ValueError("matrix 必须是 3×3 的有限数矩阵")

        coeffs = []
        for row in rows:
            try:
                items = list(row)
            except TypeError as exc:
                raise ValueError("matrix 必须是 3×3 的有限数矩阵") from exc
            if len(items) != 3:
                raise ValueError("matrix 必须是 3×3 的有限数矩阵")
            for x in items:
                if not isinstance(x, (int, float)) or not math.isfinite(x):
                    raise ValueError("matrix 必须是 3×3 的有限数矩阵")
                coeffs.append(float(x))
        return tuple(coeffs)

    @staticmethod
    def _check_rgb(rgb):
        """校验 rgb 为长度 3、分量有限且落在 [0, 1] 的三元组。"""
        try:
            length = len(rgb)
        except TypeError as exc:
            raise ValueError("rgb 必须是长度为 3、分量在 [0, 1] 内的有限数三元组") from exc
        if length != 3:
            raise ValueError("rgb 必须是长度为 3、分量在 [0, 1] 内的有限数三元组")

        values = []
        for x in rgb:
            if not isinstance(x, (int, float)) or not math.isfinite(x):
                raise ValueError("rgb 必须是长度为 3、分量在 [0, 1] 内的有限数三元组")
            if x < 0.0 or x > 1.0:
                raise ValueError("rgb 必须是长度为 3、分量在 [0, 1] 内的有限数三元组")
            values.append(float(x))
        return values

    def apply(self, rgb):
        """单像素变换：九次乘加，返回变换后的三元组。"""
        r, g, bl = self._check_rgb(rgb)
        m = self._coeffs
        return (
            m[0] * r + m[1] * g + m[2] * bl,
            m[3] * r + m[4] * g + m[5] * bl,
            m[6] * r + m[7] * g + m[8] * bl,
        )

    def apply_image(self, image):
        """整图变换：空图返回空列表；否则逐像素九次乘加，不建中间张量。"""
        if not image:
            return []
        a, b, c, d, e, f, g, h, i = self._coeffs
        return [
            [
                (
                    a * r + b * gg + c * bl,
                    d * r + e * gg + f * bl,
                    g * r + h * gg + i * bl,
                )
                for (r, gg, bl) in row
            ]
            for row in image
        ]

    def invertible(self):
        """是否可逆：预计算逆矩阵存在即为可逆。"""
        return self._inverse is not None

    def invert(self, rgb):
        """逆变换：奇异矩阵调用抛 ValueError，否则对 rgb 做逆矩阵的九次乘加。"""
        inv = self._inverse
        if inv is None:
            raise ValueError("矩阵奇异，不存在逆变换")
        r, g, bl = self._check_rgb(rgb)
        return (
            inv[0] * r + inv[1] * g + inv[2] * bl,
            inv[3] * r + inv[4] * g + inv[5] * bl,
            inv[6] * r + inv[7] * g + inv[8] * bl,
        )

    def preserves_gray(self):
        """是否保持灰轴：只有三行行和都等于 1 时为 True。"""
        s0, s1, s2 = self._row_sums
        return s0 == 1.0 and s1 == 1.0 and s2 == 1.0

    def determinant(self):
        """行列式。"""
        return self._det
