"""边缘还得按面积筛：一两像素的碎边留着只是噪点。构造参数 low 与 high 为 [0,1] 内有限数且 high 大于 low，min_area 为正整数，否则抛 ValueError。detect(image) 返回过滤后的 0/1 边缘图；components(image) 返回保留块数；dropped() 返回被面积过滤掉的块数；density(image) 返回边缘占比；strong(image) 返回强边图。边界：high 不大于 low、min_area 为 0、像素越界、像素 NaN、空图，都要给出确定行为；其中前四类抛 ValueError，空图返回空列表。硬性能：二十万像素 detect 耗时不超过 300 毫秒；朴素做法递归扩张，必然超时。结构性要求：必须维护「待扩张队列 + 已访问位图 + 块面积表」三张结构，用队列做 8 连通判定。领域约束：detect 保留下来的每一块 8 连通面积都不得小于 min_area，且 components 必须等于保留块数。"""


class EdgeArea:
    """边缘还得按面积筛：一两像素的碎边留着只是噪点。构造参数 low 与 high 为 [0,1] 内有限数且 high 大于 low，min_area 为正整数，否则抛 ValueError。detect(image) 返回过滤后的 0/1 边缘图；components(image) 返回保留块数；dropped() 返回被面积过滤掉的块数；density(image) 返回边缘占比；strong(image) 返回强边图。边界：high 不大于 low、min_area 为 0、像素越界、像素 NaN、空图，都要给出确定行为；其中前四类抛 ValueError，空图返回空列表。硬性能：二十万像素 detect 耗时不超过 300 毫秒；朴素做法递归扩张，必然超时。结构性要求：必须维护「待扩张队列 + 已访问位图 + 块面积表」三张结构，用队列做 8 连通判定。领域约束：detect 保留下来的每一块 8 连通面积都不得小于 min_area，且 components 必须等于保留块数。"""

    def __init__(self, low, high, min_area):
        """构造"""
        raise NotImplementedError

    def detect(self, image):
        """边缘图"""
        raise NotImplementedError

    def components(self, image):
        """保留块数"""
        raise NotImplementedError

    def dropped(self):
        """被滤块数"""
        raise NotImplementedError

    def density(self, image):
        """占比"""
        raise NotImplementedError

    def strong(self, image):
        """强边"""
        raise NotImplementedError
