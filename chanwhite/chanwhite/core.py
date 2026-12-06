"""chanwhite：通道矩阵（3×3）变换与灰轴保持。

仅使用 Python 标准库。核心结构在构造时一次性建好：

* ``matrix9``  —— 行主序展开的 9 元组 ``(m00..m22)``，所有逐像素运算只读它；
* ``row_sums`` —— 三行行和向量 ``(r0, r1, r2)``，用于判定灰轴保持；
* ``inverse9`` —— 构造期预计算的逆矩阵（行主序 9 元组）；奇异时为 ``None``。

单像素变换严格执行矩阵-向量乘法的 9 次乘加（3 行 × 3 分量），
``apply_image`` 走无中间张量的紧凑嵌套循环，避免 20 万像素级别的临时对象。
"""

import math


def _is_finite_number(value):
    """是否为可参与浮点运算的有限实数（接受 int/float，拒绝 NaN/Inf/字符串等）。"""
    if isinstance(value, bool):
        return True
    if isinstance(value, int):
        try:
            return math.isfinite(float(value))
        except OverflowError:
            return False
    if isinstance(value, float):
        return math.isfinite(value)
    return False


class ChanWhite:
    """3×3 通道矩阵：调色变换、灰轴保持判定与逆变换。

    参数
    ----
    matrix:
        3×3 有限数矩阵（嵌套序列或行主序可展开的等价结构）。形状不符、
        含 NaN/Inf 或非数值分量时构造即抛 ``ValueError``。
    """

    def __init__(self, matrix):
        self.matrix9 = self._parse_matrix(matrix)
        m = self.matrix9

        # 结构二：行和向量（按行主序的三行分别求和）
        self.row_sums = (
            m[0] + m[1] + m[2],
            m[3] + m[4] + m[5],
            m[6] + m[7] + m[8],
        )

        # 行列式（标准 3×3 公式，只算一次）
        self._det = self._determinant(m)

        # 结构三：预计算逆矩阵（Gauss-Jordan + 部分主元，构造期只算一次）
        self.inverse9, self._singular = self._precompute_inverse(m)
        if self._det == 0.0:
            # 公式行列式精确为 0 时同样判定奇异（与消元结果互为双保险）
            self._singular = True
            self.inverse9 = None

    # ------------------------------------------------------------------
    # 构造与校验
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_matrix(matrix):
        """把构造参数规范化为行主序 9 元组 float；任何不合规都抛 ValueError。"""
        try:
            rows = list(matrix)
        except TypeError:
            raise ValueError("matrix 必须是 3×3 的有限数矩阵") from None

        if len(rows) != 3:
            raise ValueError("matrix 必须恰好包含 3 行（3×3 矩阵）")

        flat = []
        for row in rows:
            try:
                entries = list(row)
            except TypeError:
                raise ValueError("matrix 的每一行都必须包含 3 个分量") from None

            if len(entries) != 3:
                raise ValueError("matrix 的每一行都必须恰好包含 3 个分量")

            for value in entries:
                if not _is_finite_number(value):
                    raise ValueError("matrix 的每个分量都必须是有限数（不能为 NaN 或 Inf）")
                flat.append(float(value))

        return tuple(flat)

    @staticmethod
    def _validate_rgb(rgb):
        """校验单个 rgb 三元组：长度 3、数值、有限且落在 [0, 1]。返回 float 三元组。"""
        try:
            r, g, b = rgb
        except (TypeError, ValueError):
            raise ValueError("rgb 必须是长度为 3 的数值序列") from None

        try:
            in_range = (
                0.0 <= r <= 1.0
                and 0.0 <= g <= 1.0
                and 0.0 <= b <= 1.0
            )
        except TypeError:
            raise ValueError("rgb 的每个分量都必须是数值") from None

        if not in_range:
            # 链式比较对 NaN 得到 False，因此 NaN 也在此被拒绝
            raise ValueError("rgb 的每个分量都必须落在 [0, 1] 区间内")

        return float(r), float(g), float(b)

    # ------------------------------------------------------------------
    # 矩阵数学（构造期使用，不在逐像素热路径上）
    # ------------------------------------------------------------------

    @staticmethod
    def _determinant(m):
        """行主序 9 元组的 3×3 行列式。"""
        a, b, c, d, e, f, g, h, i = m
        return (
            a * (e * i - f * h)
            - b * (d * i - f * g)
            + c * (d * h - e * g)
        )

    @staticmethod
    def _precompute_inverse(m):
        """带部分主元的 Gauss-Jordan 消元求逆。

        返回 ``(inverse9, singular)``：
        主元精确为 0（如重复行/零行）时矩阵奇异，``inverse9`` 为 ``None``。
        """
        aug = [
            [m[0], m[1], m[2], 1.0, 0.0, 0.0],
            [m[3], m[4], m[5], 0.0, 1.0, 0.0],
            [m[6], m[7], m[8], 0.0, 0.0, 1.0],
        ]
        n = 3

        for col in range(n):
            pivot_row = col
            best = abs(aug[col][col])
            for r in range(col + 1, n):
                candidate = abs(aug[r][col])
                if candidate > best:
                    best = candidate
                    pivot_row = r

            if best == 0.0:
                return None, True

            if pivot_row != col:
                aug[col], aug[pivot_row] = aug[pivot_row], aug[col]

            pivot = aug[col][col]
            pivot_line = aug[col]
            for j in range(col, 2 * n):
                pivot_line[j] /= pivot

            for r in range(n):
                if r == col:
                    continue
                factor = aug[r][col]
                if factor == 0.0:
                    continue
                line = aug[r]
                for j in range(col, 2 * n):
                    line[j] -= factor * pivot_line[j]

        inverse9 = tuple(aug[i][n + j] for i in range(n) for j in range(n))
        return inverse9, False

    # ------------------------------------------------------------------
    # 对外 API
    # ------------------------------------------------------------------

    def apply(self, rgb):
        """对单个 rgb 三元组施加通道矩阵，返回变换后的三元组。

        每像素恰好使用 ``matrix9`` 的 9 个分量做九次乘加，不建任何中间张量。
        """
        r, g, b = self._validate_rgb(rgb)
        m = self.matrix9
        return (
            m[0] * r + m[1] * g + m[2] * b,
            m[3] * r + m[4] * g + m[5] * b,
            m[6] * r + m[7] * g + m[8] * b,
        )

    def apply_image(self, image):
        """对整图（行 → 像素 rgb 三元组的嵌套序列）逐像素变换。

        返回同结构的 ``list[list[tuple[float, float, float]]]``；
        空图返回空列表。热路径为紧凑单层展开循环，无中间张量、无逐像素方法调用。
        """
        if not image:
            return []

        m0, m1, m2, m3, m4, m5, m6, m7, m8 = self.matrix9
        result = []

        try:
            for row in image:
                out_row = []
                append = out_row.append
                for r, g, b in row:
                    # 链式区间检查：同时拒绝越界与 NaN
                    if not (
                        0.0 <= r <= 1.0
                        and 0.0 <= g <= 1.0
                        and 0.0 <= b <= 1.0
                    ):
                        raise ValueError("rgb 的每个分量都必须落在 [0, 1] 区间内")

                    append((
                        m0 * r + m1 * g + m2 * b,
                        m3 * r + m4 * g + m5 * b,
                        m6 * r + m7 * g + m8 * b,
                    ))
                result.append(out_row)
        except TypeError as exc:
            # 结构不是「行 -> 三元组」时，给出确定的 ValueError 而非裸 TypeError
            raise ValueError("image 必须是行与 rgb 三元组构成的嵌套序列") from exc

        return result

    def invertible(self):
        """矩阵是否可逆（构造期消元已判定，不重复计算）。"""
        return not self._singular

    def invert(self, rgb):
        """用构造期预计算的逆矩阵对单个 rgb 做逆变换。

        矩阵奇异时抛 ``ValueError``；rgb 不合规同样抛 ``ValueError``。
        """
        if self._singular or self.inverse9 is None:
            raise ValueError("奇异矩阵不存在逆变换，无法调用 invert")

        r, g, b = self._validate_rgb(rgb)
        inv = self.inverse9
        return (
            inv[0] * r + inv[1] * g + inv[2] * b,
            inv[3] * r + inv[4] * g + inv[5] * b,
            inv[6] * r + inv[7] * g + inv[8] * b,
        )

    def preserves_gray(self):
        """是否保持灰轴：当且仅当三行行和都严格等于 1。

        行和均为 1 时，``apply((v, v, v))`` 的每个输出分量都等于 ``v``
        （仅有浮点舍入级误差），中性灰不会整体偏色。
        """
        return all(row_sum == 1.0 for row_sum in self.row_sums)

    def determinant(self):
        """返回 3×3 矩阵的行列式。"""
        return self._det
