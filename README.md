# Xin Yang (youngX) · 个人数字花园与博客

线上地址：https://youngboydontkill.github.io/

采用 **零依赖 Python 静态生成器 + GitHub Actions 自动编译部署** 架构，包含四大核心板块（教育经历、科研/竞赛经历、个人爱好〔摄影/音乐/健身〕、开源仓库/课程）及 Markdown 技术随笔专栏。

## 日常如何更新内容？

1. **修改个人档案、教育、科研/竞赛、摄影、音乐、健身或开源课程**：
   - 直接编辑 `content/profile.json` 即可。
   - 摄影实拍照片可放入 `static/photos/`（如 `static/photos/sunset.jpg`），然后在 `profile.json` 对应条目的 `"image"` 字段填入 `"photos/sunset.jpg"`。
2. **发布新的 Markdown 博客文章**：
   - 在 `content/posts/` 目录下新建 `.md` 文件（顶部带 `title` / `date` / `tags` / `summary`），原生支持 KaTeX 公式（`$...$` 与 `$$...$$`）与代码高亮。
3. **本地预览与上线**：
   ```bash
   python scripts/build.py
   python -m http.server 8000 --directory dist
   ```
   推送至 `main` 分支后，GitHub Actions 会自动编译 `dist/` 并部署上线。
