# 手写报告 OCR 识别系统

## 项目简介

基于 Agent 架构的手写报告 OCR 识别系统，支持本地/第三方 OCR 服务接入，自动将手写报告图片识别为 Markdown 文件，并提供 HTML 可视化预览与固定格式汇总输出。内置三步交互式初始化向导，开箱即用。

## 项目结构

```
handwritten-report-ocr/
├── config/
│   ├── agents/                  # Agent 配置文件
│   │   ├── orchestrator.md      # 主编排 Agent
│   │   ├── file_scanner.md      # 文件扫描子 Agent
│   │   ├── ocr_worker.md        # OCR 识别子 Agent
│   │   ├── summarizer.md        # 汇总生成子 Agent
│   │   └── formatter.md         # 格式化输出子 Agent
│   └── ocr_config.yaml          # OCR 服务配置
├── src/
│   ├── ocr/                     # OCR 抽象层（API 接口）
│   │   ├── base.py              # 抽象基类与接口定义
│   │   ├── local_provider.py    # 本地 Tesseract OCR
│   │   ├── tencent_provider.py  # 腾讯云 OCR
│   │   ├── baidu_provider.py    # 百度云 OCR
│   │   ├── custom_http_provider.py  # 通用 HTTP OCR（接入任意第三方）
│   │   ├── mock_provider.py     # 测试用 Mock Provider
│   │   └── __init__.py          # Provider 注册表与工厂
│   ├── interactive.py           # 三步交互式初始化向导
│   ├── scanner.py               # 文件扫描器
│   ├── markdown_writer.py       # Markdown 文件生成器
│   ├── summarizer.py            # HTML 汇总与格式化输出
│   └── main.py                  # 主入口
├── templates/
│   ├── fixed_format.md          # 默认输出格式模板
│   ├── user_format.md           # 用户自定义模板（向导自动保存）
│   └── .user_template_path      # 外部模板路径引用
├── input/                       # 放置手写报告图片的目录
├── output/
│   ├── markdown/                # 各报告的 Markdown 文件
│   ├── html/                    # HTML 汇总预览
│   └── formatted/               # 固定格式最终输出
├── logs/                        # 运行日志
├── requirements.txt
└── README.md
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

如需使用本地 OCR（Tesseract），还需安装引擎：
- **Windows**：从 https://github.com/UB-Mannheim/tesseract/wiki 下载安装
- **macOS**：`brew install tesseract tesseract-lang`
- **Linux**：`sudo apt install tesseract-ocr tesseract-ocr-chi-sim`

### 2. 运行交互式向导（默认）

```bash
python src/main.py
```

向导将引导完成三个步骤：

**第一步 — 选择待识别文件夹：**
```
[Step 1/3] Select input folder
  Folder path (or press Enter for current):
  > /path/to/your/reports

  [OK] Found 5 image file(s):
       1. report_001.jpg  (1024.5 KB)
       2. report_002.png  (2048.0 KB)
       ...
```

**第二步 — 选择 OCR 识别方式：**
```
[Step 2/3] Select OCR method
  1. Local OCR (Tesseract)     - 本地识别，无需 API Key
  2. Tencent Cloud OCR         - 腾讯云，需提供密钥
  3. Baidu Cloud OCR           - 百度云，需提供密钥
  4. Custom HTTP OCR           - 接入任意第三方服务
  5. Mock (testing only)       - 测试用，不执行真实 OCR

  Select option (1-5) [default: 5]:
```

**第三步 — 提供固定输出格式：**
```
[Step 3/3] Provide fixed output format
  1. Use built-in default template          - 使用内置默认模板
  2. Specify a template file path (.md)     - 指定模板文件路径
  3. Paste template content inline           - 直接粘贴模板内容（输入 END 结束）

  Select option (1-3) [default: 1]:
```

确认后系统自动执行完整流程。

### 3. 快速模式（跳过向导）

```bash
python src/main.py --quick
python src/main.py --quick --provider tencent
```

### 4. 审阅与修正

浏览器打开 `output/html/summary.html` 查看汇总预览。若 OCR 识别有误：
- 直接编辑 `output/markdown/` 下对应的 `.md` 文件
- 重新运行：`python src/main.py --resummarize`
- 反复修正直到满意

### 5. 生成固定格式输出

```bash
python src/main.py --format
```

自动加载向导中保存的模板。也可指定其他模板：
```bash
python src/main.py --format --template templates/your_format.md
```

## 命令一览

| 命令 | 说明 |
|------|------|
| `python src/main.py` | 交互式三步向导（默认） |
| `python src/main.py --quick` | 快速模式，使用配置文件默认值 |
| `python src/main.py --quick --provider local` | 快速模式，指定 OCR Provider |
| `python src/main.py --resummarize` | 编辑 Markdown 后重新生成 HTML |
| `python src/main.py --format` | 生成固定格式输出 |
| `python src/main.py --format --template path` | 使用自定义模板生成输出 |

## OCR 服务支持

| Provider | 类型 | 依赖 |
|----------|------|------|
| **local**（Tesseract） | 本地 | Tesseract 引擎 + pytesseract + Pillow |
| **tencent** | 云 API | tencentcloud-sdk-python + API Key |
| **baidu** | 云 API | requests + API Key |
| **custom_http** | 云 API | requests + 服务端点 |
| **mock** | 本地 | 无（测试用） |

### 切换 Provider（快速模式）

编辑 `config/ocr_config.yaml`：
```yaml
active: local  # local | tencent | baidu | custom_http | mock
```

### 接入新 OCR 服务

1. 在 `src/ocr/` 下新建文件，继承 `BaseOCRProvider`
2. 实现 `recognize()` 和 `health_check()` 方法
3. 在 `src/ocr/__init__.py` 的 `PROVIDER_REGISTRY` 中注册
4. 在 `config/ocr_config.yaml` 中添加配置块

## 模板占位符

| 占位符 | 替换内容 |
|--------|----------|
| `{{timestamp}}` | 生成时间 |
| `{{total_reports}}` | 报告总数 |
| `{{report_sections}}` | 自动生成的各报告分段 |
| `{{all_content}}` | 所有内容拼接（可用于 AI 二次总结） |

## Agent 架构

| Agent | 类型 | 职责 |
|-------|------|------|
| Orchestrator（主编排） | reasoning | 主协调器，管理全流程与迭代循环 |
| File Scanner（文件扫描） | Explore | 扫描目录，验证文件类型与大小 |
| OCR Worker（识别执行） | general-purpose | 执行 OCR，生成 Markdown 文件 |
| Summarizer（汇总生成） | general-purpose | 生成 HTML 可视化预览 |
| Formatter（格式化输出） | general-purpose | 按用户模板生成固定格式输出 |

## 业务流程

```
向导第一步（选文件夹） -> 第二步（选 OCR） -> 第三步（定格式）
    |
    v
扫描图片 -> OCR 识别 -> 生成 Markdown -> HTML 预览
                                            |
                                  用户审阅 HTML
                                            |
                       +--------+-----------+-----------+
                       |                                    |
                  识别有误？                             确认无误
                       |                                    |
                编辑 Markdown                         固定格式输出
                       |
                重新汇总 HTML
                       |
                 再次审阅...
```

## 迭代修正机制

系统核心特性之一是「编辑-重汇总」循环：

1. 首次运行后，浏览器查看 `output/html/summary.html`
2. 发现 OCR 识别错误时，直接编辑 `output/markdown/` 下对应的 `.md` 文件
3. 运行 `python src/main.py --resummarize`，系统跳过 OCR，直接从编辑后的 Markdown 重新生成 HTML
4. 重复步骤 2-3 直到内容准确
5. 运行 `python src/main.py --format` 生成最终固定格式输出

Markdown 文件顶部包含 YAML 元数据（来源图片、OCR Provider、置信度、时间戳、状态），编辑正文时请勿删除元数据块。
