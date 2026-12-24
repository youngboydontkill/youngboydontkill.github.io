---
title: 从最优传输流匹配到人形机器人全身运动控制：我的学习地图
date: 2026-11-27
tags: [Robotics, Humanoid, Flow Matching, Diffusion]
summary: 当生成式模型的向量场不再推动二维像素，而是驱动 30 自由度双足人形机器人的关节力矩时，控制理论与生成模型交汇出了怎样的火花？
---

## 当扩散模型遇见牛顿力学

在学习生成模型与机器人学的交叉地带时，一个最让我着迷的洞察是：**机器人控制中的“多模态动作选择”与图像生成中的“复杂分布采样”在数学上是同源的**。

当一台人形机器人面对对称障碍物或受到突然推力时，确定性均方误差回归会输出条件期望：

$$\hat{\mathbf{a}}^*(\mathbf{o}) = \mathbb{E}[\mathbf{a} \mid \mathbf{o}]$$

从而把“迈左脚”和“迈右脚”平均成一个原地摔倒的动力学禁区。而采用**条件流匹配（Conditional Flow Matching）**，我们学习从高斯源噪声 $\mathbf{A}^0 \sim \mathcal{N}(\mathbf{0}, \mathbf{I})$ 沿直线路径流向连贯动作块 $\mathbf{A}^1$ 的速度场：

$$\mathbf{A}^\tau = (1 - \tau)\mathbf{A}^0 + \tau \mathbf{A}^1, \qquad \mathcal{L}_{\text{CFM}}(\theta) = \mathbb{E}\Big[\big\| \mathbf{v}_\theta(\mathbf{A}^\tau, \tau, \mathbf{o}) - (\mathbf{A}^1 - \mathbf{A}^0) \big\|_2^2\Big]$$

配合底层 **500–1000 Hz** 的 Sim-to-Real 强化学习全身平衡小脑，既保留了大脑的多模态灵巧表达力，又守住了物理世界的实时稳定底线。

## 延伸阅读

- [Robotics From Zero：双路径反溯现代机器人学课程](https://youngboydontkill.github.io/robotics-from-zero/)
- [扩散模型教程 第 15 章：具身智能与人形机器人运动控制](https://youngboydontkill.github.io/diffusion-tutorial/chapter15.html)
