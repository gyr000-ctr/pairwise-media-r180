# chanwhite

## 题面（可直接粘贴）

通道矩阵不能只顾着调色：灰轴必须保住，否则中性色会整体偏。构造参数 matrix 是 3×3 有限数矩阵，否则抛 ValueError。apply(rgb) 返回变换三元组；apply_image(image) 返回整图；invertible() 返回是否可逆；invert(rgb) 返回逆变换；preserves_gray() 返回是否保持灰轴；determinant() 返回行列式。边界：矩阵形状不符、分量 NaN、rgb 越界、空图、奇异矩阵调 invert，都要给出确定行为；其中前三类与奇异矩阵调 invert 抛 ValueError，空图返回空列表。硬性能：二十万像素 apply_image 总耗时不超过 300 毫秒；朴素做法建中间张量，必然超时。结构性要求：必须维护「行主序 9 元组 + 行和向量 + 预计算逆矩阵」三张结构，每像素只做九次乘加。领域约束：只有三行行和都等于 1 时 preserves_gray 才为 True；且此时 apply((v, v, v)) 必须仍为 (v, v, v)。 工作目录为仓库内的 chanwhite/。 验收：cd chanwhite && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd chanwhite && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图像处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
