# gammaband

## 题面（可直接粘贴）

三个通道的伽马常常不同：要各自查表，同时保证端点不动、反函数能回得去。构造参数 gammas 是长度 3 的正有限数序列（每个不超过 10），levels 为正整数，否则抛 ValueError。lookup(v, ch) 返回该通道映射值，ch 取 0 到 2；apply_image(image) 返回整图；inverse(v, ch) 返回反函数值；monotone(ch) 返回该通道是否单调不减。边界：gammas 长度不是 3、gamma 越界、levels 为 0、v 越界、像素 NaN，都要给出确定行为；全部抛 ValueError。硬性能：二十万像素 apply_image 总耗时不超过 250 毫秒；朴素做法逐像素重算幂，必然超时。结构性要求：必须维护「三张长度 levels 的查找表」，求值只做一次下标与插值。领域约束：每个通道 lookup(0)==0 且 lookup(1)==1，inverse 必须与 lookup 互为反函数（误差不超过 2/levels）。 工作目录为仓库内的 gammaband/。 验收：cd gammaband && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd gammaband && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图像处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
