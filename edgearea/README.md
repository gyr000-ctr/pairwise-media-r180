# edgearea

## 题面（可直接粘贴）

边缘还得按面积筛：一两像素的碎边留着只是噪点。构造参数 low 与 high 为 [0,1] 内有限数且 high 大于 low，min_area 为正整数，否则抛 ValueError。detect(image) 返回过滤后的 0/1 边缘图；components(image) 返回保留块数；dropped() 返回被面积过滤掉的块数；density(image) 返回边缘占比；strong(image) 返回强边图。边界：high 不大于 low、min_area 为 0、像素越界、像素 NaN、空图，都要给出确定行为；其中前四类抛 ValueError，空图返回空列表。硬性能：二十万像素 detect 耗时不超过 300 毫秒；朴素做法递归扩张，必然超时。结构性要求：必须维护「待扩张队列 + 已访问位图 + 块面积表」三张结构，用队列做 8 连通判定。领域约束：detect 保留下来的每一块 8 连通面积都不得小于 min_area，且 components 必须等于保留块数。 工作目录为仓库内的 edgearea/。 验收：cd edgearea && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd edgearea && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图像处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
