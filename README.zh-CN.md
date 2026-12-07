# AI Setup Community

面向 Antigravity 与 Codex 的轻量 AI 开发环境配置框架。把通用规则、按需 Skills、项目工作流、验收标准统一起来，不再让每个项目加载大量无关能力。

## 快速开始

安装 Git 和 Python 3.10+；无需 API Key。先克隆：

```sh
git clone https://github.com/mrlin728/ai-setup-community.git
cd ai-setup-community
python3 ai_setup.py project list
python3 ai_setup.py skills list
```

选择一个已存在的项目目录，先预演再初始化：

```sh
python3 ai_setup.py project init ai-app --project /path/to/project --dry-run
python3 ai_setup.py project init ai-app --project /path/to/project
python3 ai_setup.py doctor --project /path/to/project
```

支持四种项目：外贸企业网站（export-web）、AI 应用（ai-app）、商业视频（commercial-video）、商业文档（business-docs）。高端网站可在首次初始化时额外加入 `--bundle creative-web`。

在 AI 工具中打开项目，填写 `.agents/ai-setup/BRIEF.md`，要求 AI 阅读项目工作流与验收清单。已有规则与文件不会被覆盖；有冲突时人工合并。

## 可选全局规则与 Hooks

```sh
python3 ai_setup.py rules sync --agent all --dry-run
python3 ai_setup.py rules sync --agent all
python3 ai_setup.py hooks install --dry-run
```

全局规则需要显式启用。原生 Hooks 仍是实验功能（macOS/Linux），已有配置不覆盖；请确认实际客户端兼容性再启用。它们不是安全沙箱。

社区版不包含私人知识库、备份、账号、API 密钥或第三方 Skills 副本；只提供自有能力与上游参考。完整用法见 [英文文档](README.md)。
