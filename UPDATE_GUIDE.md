# 个人主页更新指南

站点：https://youngboydontkill.github.io/
原理：改内容 → `git push` 到 `main` → GitHub Actions 自动构建并部署（约 1~2 分钟）。
部署后浏览器请 `Ctrl+Shift+R` 强刷，避免旧缓存。

## 0. 目录速览

| 路径 | 作用 |
|---|---|
| `content/profile.json` | 所有主页文字内容（教育、科研竞赛、爱好、奖项…） |
| `content/posts/*.md` | 技术随笔（Markdown） |
| `static/photos/` | 图片 |
| `static/videos/` | 视频 |
| `scripts/build.py` | 生成器（一般不用改） |
| `static/assets/style.css` | 样式 |

## 1. 通用发布流程

在仓库目录 `C:\Users\yangx\.gemini\antigravity\scratch\youngboydontkill.github.io` 下：

```powershell
python scripts/build.py          # 可选：本地构建检查，结果在 dist/
git add -A
git commit -m "update: 说明你改了什么"
git push origin main
```

可选本地预览：`python -m http.server 8000 --directory dist`，浏览器打开 http://localhost:8000。

> 注意 JSON 格式：每项之间要有英文逗号，最后一项后面不能有逗号，引号用英文 `"`。改坏了构建会报错，线上不会变。

## 2. 各板块怎么改

### 2.1 教育经历
改 `profile.json` 的 `education` 数组：`period / school / degree / highlights / tags`。

### 2.2 科研 / 竞赛经历
`research_and_competitions` 数组，每项一条：
```json
{
  "category": "research",           // research=科研，competition=竞赛
  "categoryLabel": "科研经历",       // 竞赛写 "竞赛经历"
  "period": "2026.11 — 至今",
  "title": "标题",
  "org": "单位/赛事",
  "role": "角色",
  "summary": "简介",
  "metrics": ["标签1", "标签2"],
  "photos": [],                      // 仅竞赛：照片，见下
  "link": "", "linkText": ""         // 可选：详情链接
}
```
想让新条目排在最前就放在数组最前面。

### 2.3 竞赛照片（每次显示一张，左右滑动）
1. 图片放进 `static/photos/`（建议 1MB 以内，文件名用英文）。
2. 在对应竞赛的 `photos` 里追加：
```json
"photos": [
  { "src": "photos/xxx.jpg", "caption": "图片说明" },
  { "src": "photos/yyy.jpg", "caption": "第二张" }
]
```
`photos` 为空 `[]` 时会显示「照片预留位」。

### 2.4 荣誉奖项
`awards` 数组：`{ "date": "2026.07", "title": "...", "level": "..." }`。

### 2.5 主页头像
替换 `static/photos/avatar_hero.jpg`（同名覆盖），或改 `profile.json` 里的 `avatarImage`。头像框为 3:4 竖幅，竖构图人像效果最好。

### 2.6 爱好 · 摄影
`hobbies.photography`：
- `gear`：器材标签数组。
- `photos`：作品卡片，把示例占位换成真实作品：
```json
{
  "title": "作品名",
  "location": "地点",
  "exif": "35mm · f/2.0 · 1/250s · ISO 400",
  "story": "一句话故事",
  "palette": ["#1e3a8a", "#ea580c", "#fbbf24"],
  "image": "photos/your_photo.jpg"
}
```
照片先放进 `static/photos/`。

### 2.7 爱好 · 音乐
- `hobbies.music.nowPlaying`：当前单曲循环（title / artist / mood）。
- `hobbies.music.shelves`：唱片架卡片（genre / album / artist / note / accent 颜色）。
- **视频**：文件放 `static/videos/`，在 `hobbies.music.videos` 追加：
```json
{ "src": "videos/music_02.mp4", "title": "标题", "caption": "说明" }
```
视频显示在独立页面 `music-videos.html`（主页音乐标签里有按钮入口）。建议单个视频控制在几十 MB 内（GitHub 单文件上限 100MB，仓库建议总体 < 1GB）。

### 2.8 爱好 · 健身
`hobbies.fitness`：`split`（训练分化）、`stats`（数据卡片）、`logs`（训练记录）。

### 2.9 开源仓库 / 课程
- **自建课程与仓库**：在 `profile.json` 的 `courses_and_repos` 数组中，复制一条已有条目，改名称、描述、链接、标签即可。
- **GitHub Star 分类目录**：维护在 `content/stars.json` 中（按分类对象组织 `slug / title / enTitle / icon / accent / summary / highlights / repos`）。主页 `#courses` 板块只展示分类目录卡片，执行 `python scripts/build.py` 并推送后会自动生成 `dist/stars/<slug>.html` 与 `dist/stars/index.html` 仓库列表页。

### 2.10 技术随笔与外部笔记（Markdown / 飞书文档）
- **飞书等外部笔记**：在 `profile.json` 的 `external_notes` 数组里按已有格式追加 `name / badge / accent / description / siteUrl / tags`，会以与开源教程相同的卡片形式显示在「技术随笔与笔记」板块中。
- **站内 Markdown 随笔 / 杂七杂八**：在 `content/posts/` 新建 `xxx.md`（若在文件头加上 `category: misc` 或 `category: philosophy`，会自动归入首页「06 · 杂七杂八」栏目；不加则归入「05 · 技术随笔与笔记」），文件头必须有：
```markdown
---
title: 文章标题
date: 2026-12-24
tags: [Tag1, Tag2]
summary: 一两句摘要
---

## 正文从这里开始
支持 KaTeX 公式（$E=mc^2$）和代码高亮。
```
推送后自动出现在「随笔」列表和站内搜索里。

## 3. 常见问题

- **推送后页面没变**：等 1~2 分钟；强刷 `Ctrl+Shift+R`；到 GitHub 仓库的 Actions 页看最近一次 `pages` 是否绿色。偶发部署失败时，空提交重推一次即可：`git commit --allow-empty -m "retry"; git push origin main`。
- **构建报错**：多半是 JSON 逗号/引号问题，运行 `python scripts/build.py` 看提示行号。
- **隐私**：避免写手机号、邮箱、家乡、精确 GPA/排名等；昵称统一为 Edison。
- **改样式**：编辑 `static/assets/style.css`；改页面结构编辑 `scripts/build.py`（可以让我来改）。
