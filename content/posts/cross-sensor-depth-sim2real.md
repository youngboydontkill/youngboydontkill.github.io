---
title: 研究生课题整理：从扩散模型到在线感知——跨传感器适配的仿真深度真实化研究
date: 2026-11-06
tags: [Research, Diffusion, Sim-to-Real, Depth Perception, Humanoid]
summary: 面向腿足与人形机器人非结构化地形运动控制的感知域差异难题，基于冻结 Stable Diffusion 主干结合 LoRA、Spatial Adapter、128 维 Sensor Embedding 与多辅助头监督，通过离线 Diffusion Teacher 到轻量 CNN Student 蒸馏实现跨传感器深度真实化与在线实时感知。
---

## 1. 研究背景与核心问题

在 Isaac Lab 等大规模并行物理仿真平台中，基于深度强化学习的腿足与人形机器人运动控制已展现出色潜力。深度相机（如 Intel RealSense、Gemini 335L）直接编码地形起伏、台阶高度与障碍物三维几何，是驱动盲走之外感知运控的核心传感器。

然而，**感知侧的 Sim-to-Real 域偏差**严重制约了策略向真实硬件的零样本迁移，主要体现在三大挑战：

- **仿真与真实成像的物理鸿沟**：仿真渲染的深度图几何精确，却缺少真实传感器特有的噪声分布、量程截断与无效空洞（Holes）。
- **传感器特异性（Sensor Specificity）**：不同型号深度相机在噪声模式、有效量程与空洞特性上存在显著域差异；传统域随机化难以精准标定目标相机特性，过度随机化反而会损害下游控制策略性能。
- **局部几何保真与实时部署的矛盾**：通用深度真实化（如全量微调 Stable Diffusion 的 Stable-Sim2Real）既难以保证楼梯边缘、障碍轮廓等局部几何结构精度，又因多步迭代去噪开销过大，无法直接部署于机器人在线实时感知链路。

给定仿真深度图 $D_{\text{sim}}$ 与目标传感器标识 $s$，课题旨在学习传感器特定的映射函数 $f_{\theta}(D_{\text{sim}}, s) \to \hat{D}_{\text{real}}^{(s)}$，使其在全局分布与局部关键几何边缘上逼近特定真实传感器的成像分布，并满足下游实时控制的计算约束。

## 2. 核心方法：跨传感器 Diffusion Teacher → 轻量 CNN Student

整体框架采用**“离线高质量扩散教师生成 + 在线轻量学生实时推理”**的两阶段解耦范式：

### 2.1 参数高效的跨传感器 Diffusion Teacher 微调

保持预训练 Stable Diffusion 的 VAE、ControlNet 与 Stage-II U-Net 主干权重冻结，仅引入以下轻量化可训练模块：

- **Attention LoRA（全局域高效适配）**：针对新传感器所需的权重变化集中在低维子空间的先验，在 U-Net 注意力线性投影层注入低秩分解更新：

$$W' = W_0 + \Delta W = W_0 + B A, \qquad B \in \mathbb{R}^{d \times r},\; A \in \mathbb{R}^{r \times k},\; r \ll \min(d, k)$$

- **Spatial Adapter（局部空间几何修正）**：在 U-Net 各级 ResBlock 后插入轻量级瓶颈卷积模块，结合局部空间特征提取与传感器条件调制，针对性强化台阶边缘、障碍物轮廓等高频局部几何结构适配。
- **128 维 Sensor Embedding**：通过传感器嵌入向量将不同深度相机的成像特性注入条件路径，使单一微调模型支持跨传感器型号统一适配。

### 2.2 多维度辅助头联合监督（Multi-Head Prediction）

为给下游运动控制与导航策略预留丰富的任务相关接口，在网络输出端设计三个可选辅助预测头联合监督：

- **Validity Head**：预测像素级有效性掩码，精准刻画真实深度相机中的无效空洞区域；
- **Confidence Head**：输出像素级深度置信度，量化局部预测的可靠程度；
- **Edge Head**：聚焦深度图中的几何边界区域，防止去噪过程中台阶与障碍物边缘发生模糊或坍塌。

### 2.3 离线 Teacher 生成与轻量 CNN Student 在线部署

微调后的 Diffusion Teacher 虽具备优异的跨传感器深度真实化能力，但 50 步 DDIM 迭代不适合直接放进高频机载感知闭环。因此采用离线-在线蒸馏策略：

- 利用 Diffusion Teacher 对仿真采集数据离线批量生成带有目标传感器真实成像特性的监督样本；
- 训练轻量级 **CNN Student** 网络进行单步前向推理，同时保留有效性、置信度与几何边界输出接口，实现**高质量仿真深度真实化**与**机载低延迟在线感知**的兼得。

## 3. 实验验证体系

- **LoRA 与 Spatial Adapter 消融实验**：对比 `Raw`、`LoRA-Only`、`Spatial Adapter-Only` 与 `Full` 四个模型（在相同场景、共享初始噪声与 50 步 DDIM 设置下），采用 **平均绝对误差（MAE）**、**90 分位绝对误差（P90）** 以及 **真实深度边缘附近误差** 三个指标，定量验证全局低秩适配与局部空间修正的互补性。
- **中间特征干预实验（Feature Intervention）**：保持输入、扩散噪声与时间步完全一致，对完整模型进行特征干预前向计算，通过比较 U-Net 输出特征差分的平均强度与响应能量，从机理层面剖析 LoRA 与 Spatial Adapter 的特征分工。
- **辅助头可视化与 CNN Student 对比**：验证 Validity / Confidence / Edge 辅助头输出质量，并在仿真环境中对比 CNN Student 增强前后的深度感知真实化效果。

## 4. 方案核心优势总结

- **参数高效适配**：冻结庞大扩散主干，通过 LoRA + Spatial Adapter 实现低成本跨传感器迁移；
- **兼顾全局与局部差异**：Attention LoRA 对齐全局成像分布，Spatial Adapter 与 Edge Head 守住台阶/障碍物等关键局部几何结构；
- **面向真实部署闭环**：离线 Diffusion Teacher 解决观测真实度上限，轻量 CNN Student 解决机载实时推理速度，并保留置信度与有效性接口服务下游运控策略。
