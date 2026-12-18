# AI Setup Community

面向 Antigravity 与 Codex 的轻量 AI 开发环境配置框架。把通用规则、按需 Skills、项目工作流、验收标准统一起来，不再让每个项目加载大量无关能力。

## 快速开始

在仓库根目录使用 Python 3.10+ 运行。CLI 只用标准库，无需账号或密钥。克隆仓库和 Stop 检查需要 Git。

```sh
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

在 AI 工具中打开项目，填写 `.agents/ai-setup/BRIEF.md`，要求 AI 阅读项目工作流与验收清单。初始化保留已有的 `AGENTS.md`，可手动合并 `AGENTS-snippet.md`。Antigravity 的项目规则只放简短指引，避免重复加载整段说明。

再次初始化可加 `--preview-migration` 或 `--dry-run` 预览。配置、包、清单或受管文件冲突时，整批停止并返回非零状态，预览也会报告冲突。需要切换配置时，建议先在空目录生成对照版本，再手动合并。单独执行 `skills install` 不改项目清单。

## 可选全局规则与 Hooks

```sh
python3 ai_setup.py rules sync --agent all --dry-run
python3 ai_setup.py rules sync --agent all
python3 ai_setup.py hooks install --dry-run
```

全局规则默认写入 `~/.codex/AGENTS.md` 和 `~/.gemini/config/rules/global-behavior.md`。Codex 优先使用绝对路径 `CODEX_HOME`，即使指定了 `--home` 也如此。隔离测试前请取消该变量或将它指向测试目录。旧版全局文件 `ai-setup-community.md` 需要手动检查，避免重复加载。

`rules sync` 在 `~/.local/state/ai-setup-community/state.json` 保存路径和内容的 SHA-256 摘要。首次创建或内容一致时记录基线，本地未改动时自动升级，仅本地修改时保留。双方修改不一致或未受管文件内容不同时，整批停止并显示摘要。手动删除的文件默认不恢复，可显式加 `--restore-deleted`。预演不写状态。

原生 Hooks 仅供 macOS/Linux 实验使用，保留已有配置。安装时才生成本机命令。PreToolUse 使用匹配分组，Stop 使用扁平数组。请保留客户端权限控制，并在实际客户端验证。

## 验证

```sh
python3 -m unittest discover -s tests -p "test_*.py" -v
python3 ai_setup.py doctor
python3 ai_setup.py public-check
```

Doctor 检查目录清单、引用文件、项目入口、全局规则差异和 Hook 安装。未启用的可选项只提示，受管规则缺失或内容改变会返回非零状态。公开检查会拦截常见密钥、个人目录、禁用文件和协议错误。

社区版不包含私人知识库、备份、账号、API 密钥或第三方 Skills 副本；只提供自有能力与上游参考。完整用法见 [英文文档](README.md)。
