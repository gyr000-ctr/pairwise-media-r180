"""通道矩阵不能只顾着调色：灰轴必须保住，否则中性色会整体偏。构造参数 matrix 是 3×3 有限数矩阵，否则抛 ValueError。apply(rgb) 返回变换三元组；apply_image(image) 返回整图；invertible() 返回是否可逆；invert(rgb) 返回逆变换；preserves_gray() 返回是否保持灰轴；determinant() 返回行列式。边界：矩阵形状不符、分量 NaN、rgb 越界、空图、奇异矩阵调 invert，都要给出确定行为；其中前三类与奇异矩阵调 invert 抛 ValueError，空图返回空列表。硬性能：二十万像素 apply_image 总耗时不超过 300 毫秒；朴素做法建中间张量，必然超时。结构性要求：必须维护「行主序 9 元组 + 行和向量 + 预计算逆矩阵」三张结构，每像素只做九次乘加。领域约束：只有三行行和都等于 1 时 preserves_gray 才为 True；且此时 apply((v, v, v)) 必须仍为 (v, v, v)。"""


class ChanWhite:
    """通道矩阵不能只顾着调色：灰轴必须保住，否则中性色会整体偏。构造参数 matrix 是 3×3 有限数矩阵，否则抛 ValueError。apply(rgb) 返回变换三元组；apply_image(image) 返回整图；invertible() 返回是否可逆；invert(rgb) 返回逆变换；preserves_gray() 返回是否保持灰轴；determinant() 返回行列式。边界：矩阵形状不符、分量 NaN、rgb 越界、空图、奇异矩阵调 invert，都要给出确定行为；其中前三类与奇异矩阵调 invert 抛 ValueError，空图返回空列表。硬性能：二十万像素 apply_image 总耗时不超过 300 毫秒；朴素做法建中间张量，必然超时。结构性要求：必须维护「行主序 9 元组 + 行和向量 + 预计算逆矩阵」三张结构，每像素只做九次乘加。领域约束：只有三行行和都等于 1 时 preserves_gray 才为 True；且此时 apply((v, v, v)) 必须仍为 (v, v, v)。"""

    def __init__(self, matrix):
        """构造"""
        raise NotImplementedError

    def apply(self, rgb):
        """单像素"""
        raise NotImplementedError

    def apply_image(self, image):
        """整图"""
        raise NotImplementedError

    def invertible(self):
        """是否可逆"""
        raise NotImplementedError

    def invert(self, rgb):
        """逆变换"""
        raise NotImplementedError

    def preserves_gray(self):
        """是否保灰"""
        raise NotImplementedError

    def determinant(self):
        """行列式"""
        raise NotImplementedError
