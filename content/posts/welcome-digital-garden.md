---
title: 欢迎来到 youngX 的数字花园：关于技术、研究与热爱的记录
date: 2026-12-24
tags: [Digital Garden, Embodied AI, Reflection]
summary: 这座个人站点由纯 Python 静态生成器与 GitHub Actions 驱动，既是我沉淀 Robotics、Diffusion 与 LLM 硬核笔记的地方，也是记录摄影、音乐与健身日常的空间。
---

## 为什么要搭建一座“数字花园”？

相比于发完即沉的社交媒体动态，我更希望拥有一块完全属于自己的静谧数字花园（Digital Garden）：

- **记录硬核技术演进**：把读过的论文、推导过的公式（从拉格朗日操纵器方程 $M(q)\ddot{q} + C(q,\dot{q})\dot{q} + g(q) = Bu + J_c^\top\lambda$ 到流匹配向量场 $\frac{d\mathbf{x}_t}{dt} = v_\theta(\mathbf{x}_t, t)$）以及亲手跑通的代码沉淀下来；
- **连通系列开源课程**：将已经上线的 [Robotics From Zero](https://youngboydontkill.github.io/robotics-from-zero/)、[Diffusion 教程（15章）](https://youngboydontkill.github.io/diffusion-tutorial/) 与 [LLM 教程](https://youngboydontkill.github.io/LLM-tutorial/) 统一收束到同一个主入口；
- **留住生活里的光影与节奏**：科研之外，摄影、音乐与健身同样构成了我观察世界的方式。

## 后续如何发布新文章？

本站点通过 GitHub Actions 在云端自动将 Markdown 预编译为独立静态 HTML，日常写作只需两步：

```bash
# 1. 在 content/posts/ 目录下新建任意 .md 文件（顶部写好 title/date/tags/summary）
# 2. 推送到 main 分支，GitHub Actions 约 30 秒内自动编译并发布上线
git add .
git commit -m "post: add new article"
git push origin main
```

期待在这里持续更新更多关于具身智能、人形机器人控制与生活日常的思考！
