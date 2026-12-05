# histclip

## 题面（可直接粘贴）

分块裁剪能压住局部对比度过度拉伸，但计数必须守恒。构造参数 tiles 为正整数，limit 为正有限数，否则抛 ValueError。histogram(image) 返回直方图；clip(image) 返回裁剪后直方图；excess() 返回裁剪总量；apply(image) 返回增强图。边界：tiles 为 0、limit 为 0、像素越界、像素 NaN，都要给出确定行为；全部抛 ValueError。硬性能：二十万像素 clip 一次总耗时不超过 250 毫秒；朴素做法每块重扫整图，必然超时。结构性要求：必须维护「每块直方图缓冲」，统计只单趟遍历一次。 工作目录为仓库内的 histclip/。 验收：cd histclip && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd histclip && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图像处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
