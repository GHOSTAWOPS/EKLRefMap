# EKLRefMap 在线文档入口

本目录包含一批已导出的 HTML 帮助页面（约 325 个）。为方便“在线文档化”浏览，我补了一个首页导航：`index.html`（分类 + 搜索 + 预览）。

另外生成了一个 NotebookLM 友好的“单页汇总”来源：`notebooklm.html`（无依赖站点 JS 渲染，便于抓取文本）。

## 使用方式

1. 进入当前目录后启动静态服务器：

```bash
python3 -m http.server 8000
```

2. 浏览器打开：

- `http://127.0.0.1:8000/index.html`

> 不建议直接用 `file://` 打开 `index.html`，因为浏览器会拦截对 `manifest.json` 的读取。

## 给 NotebookLM 使用

NotebookLM 添加“网站来源”时通常不会执行你站点的动态 JS 渲染，因此更推荐把下面这个 URL 作为来源：

- `http://127.0.0.1:8000/notebooklm.html`（本地预览）

发布到公网后，把公网的 `.../notebooklm.html` URL 粘到 NotebookLM 即可。

## 维护（可选）

如果新增/删除了 HTML 文件，可以重新生成页面清单：

```bash
python3 tools/build_manifest.py --dir . --out manifest.json
```

并重新生成 NotebookLM 汇总页：

```bash
python3 tools/export_notebooklm.py --dir . --manifest manifest.json --out notebooklm.html --links-out notebooklm-links.html
```

## 发布到公网（静态托管）

任选其一：

### 方案 A：GitHub Pages（需要把仓库公开）

1. 新建一个 GitHub 仓库（Public），把本目录内容 push 上去。
2. 仓库 Settings → Pages → “Deploy from a branch” → 选择 `main` / `/ (root)`。
3. 等待部署完成后，用页面给出的 URL 访问：
   - `https://<user>.github.io/<repo>/notebooklm.html`

### 方案 B：Netlify Drop（最快，不需要写配置）

1. 打开 `https://app.netlify.com/drop`
2. 把整个目录拖进去（或拖一个包含所有文件的 zip）
3. 拿到分配的公网域名后，用：
   - `https://<site>.netlify.app/notebooklm.html`
