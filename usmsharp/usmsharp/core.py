"""锐化会放大暗部噪声，必须带阈值，弱于阈值的细节一律不动。构造参数 radius 为正整数，amount 与 threshold 为非负有限数，否则抛 ValueError。apply(image) 返回锐化结果；mask(image) 返回高频掩码；gain() 返回强度；clamped(image) 返回是否都在 [0,1]。边界：radius 为 0、amount 为负、像素越界、像素 NaN，都要给出确定行为；全部抛 ValueError。硬性能：二十万像素 apply 一次总耗时不超过 300 毫秒；朴素做法二维全核遍历，必然超时。结构性要求：必须维护「积分图」做盒式模糊，apply 只做常数次查表。"""


class UsmSharp:
    """锐化会放大暗部噪声，必须带阈值，弱于阈值的细节一律不动。构造参数 radius 为正整数，amount 与 threshold 为非负有限数，否则抛 ValueError。apply(image) 返回锐化结果；mask(image) 返回高频掩码；gain() 返回强度；clamped(image) 返回是否都在 [0,1]。边界：radius 为 0、amount 为负、像素越界、像素 NaN，都要给出确定行为；全部抛 ValueError。硬性能：二十万像素 apply 一次总耗时不超过 300 毫秒；朴素做法二维全核遍历，必然超时。结构性要求：必须维护「积分图」做盒式模糊，apply 只做常数次查表。"""

    def __init__(self, radius, amount, threshold):
        """构造"""
        raise NotImplementedError

    def apply(self, image):
        """锐化"""
        raise NotImplementedError

    def mask(self, image):
        """掩码"""
        raise NotImplementedError

    def gain(self):
        """强度"""
        raise NotImplementedError

    def clamped(self, image):
        """是否在范围"""
        raise NotImplementedError

