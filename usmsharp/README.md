# usmsharp

## 题面（可直接粘贴）

锐化会放大暗部噪声，必须带阈值，弱于阈值的细节一律不动。构造参数 radius 为正整数，amount 与 threshold 为非负有限数，否则抛 ValueError。apply(image) 返回锐化结果；mask(image) 返回高频掩码；gain() 返回强度；clamped(image) 返回是否都在 [0,1]。边界：radius 为 0、amount 为负、像素越界、像素 NaN，都要给出确定行为；全部抛 ValueError。硬性能：二十万像素 apply 一次总耗时不超过 300 毫秒；朴素做法二维全核遍历，必然超时。结构性要求：必须维护「积分图」做盒式模糊，apply 只做常数次查表。 工作目录为仓库内的 usmsharp/。 验收：cd usmsharp && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd usmsharp && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图像处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
