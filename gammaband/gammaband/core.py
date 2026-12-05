"""三个通道的伽马常常不同：要各自查表，同时保证端点不动、反函数能回得去。构造参数 gammas 是长度 3 的正有限数序列"""


class GammaBand:
    """三个通道的伽马常常不同：要各自查表，同时保证端点不动、反函数能回得去。构造参数 gammas 是长度 3 的正有限数序列"""

    def __init__(self, gammas, levels):
        """构造"""
        raise NotImplementedError

    def lookup(self, v, ch):
        """查表"""
        raise NotImplementedError

    def apply_image(self, image):
        """整图"""
        raise NotImplementedError

    def inverse(self, v, ch):
        """反函数"""
        raise NotImplementedError

    def monotone(self, ch):
        """是否单调"""
        raise NotImplementedError

