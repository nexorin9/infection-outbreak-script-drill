# 院感暴发「剧本式」桌面推演沙盘

## 项目简介

把院感暴发判断规则建模为「分幕剧本+道具清单」桌面推演。感控专员在脱敏数据上通关，每关对应一个数据检查点（如「3天内同病区2例同病原菌」），通关=暴发链完整。输出可打印剧本PDF+通关评分报告。

核心模块：数据加载→字段映射→时间窗规则引擎→SimPy仿真→谜题界面→评分引擎。

技术栈：Python（规则引擎+SimPy）+ React（谜题界面）+ CLI。

## 功能特性

- **规则引擎**：院感暴发判断规则 YAML DSL，支持时间窗、感染源、病原菌、床位接触等条件
- **数据加载器**：床位流转、抗菌药物医嘱、微生物培养结果三源数据
- **SimPy 仿真**：模拟患者流转和感染传播，生成暴发链假设场景
- **剧本生成器**：将暴发链检测结果转换为分幕剧本格式
- **评分引擎**：计算培训评分，输出通过/失败判定
- **PDF 导出**：生成可打印的剧本PDF，供科务会彩排
- **Excel 导出**：检查点清单导出，供感控专员记录通关状态
- **React 谜题界面**：前端交互式谜题链通关界面
- **FastAPI 后端**：提供剧本生成和评分 API

## 安装步骤

### 环境要求

- Python 3.10+
- Node.js 18+（用于前端）
- npm 或 yarn

### 后端安装

```bash
cd infection-outbreak-script-drill
pip install -r requirements.txt
```

### 前端安装

```bash
cd frontend
npm install
```

## 使用示例

### 1. 导入床位流转数据

```bash
python -m cli.main import --data-type bed_transfer --file data/bed_transfer_sample.csv
```

### 2. 运行规则引擎

```bash
python -m cli.main run --rule-id R001
```

### 3. 生成剧本

```bash
python -m cli.main generate-script --output scripts/outbreak_script.txt
```

### 4. 导出 PDF

```bash
python -m cli.main export-pdf --input scripts/outbreak_script.txt --output scripts/outbreak_script.pdf
```

### 5. 计算评分

```bash
python -m cli.main score --checkpoint-results data/checkpoints.json
```

## 项目结构

```
infection-outbreak-script-drill/
├── cli/                  # CLI 主入口
├── data/                 # 数据目录
│   ├── loaders/          # 数据加载器
│   └── sample/           # 脱敏示例数据
├── engine/               # 规则引擎 & 评分引擎
├── generators/            # 剧本生成器 & 导出器
├── simulation/           # SimPy 仿真引擎
├── backend/              # FastAPI 后端服务
├── frontend/             # React 前端（可选）
├── tests/               # 单元测试
├── scripts/              # 示例运行脚本
├── requirements.txt      # Python 依赖
└── README.md
```

## 技术架构

- **规则引擎**：PyYAML + 自定义 DSL
- **仿真引擎**：SimPy 离散事件仿真
- **Web 框架**：FastAPI + uvicorn
- **前端**：React + TypeScript + Vite
- **PDF 生成**：reportlab
- **Excel 导出**：openpyxl
- **CLI**：click

## 示例规则

规则 R001：3天内同病区2例同病原菌

```yaml
rule_id: R001
name: "同病区聚集暴发"
description: "3天内同一病区出现2例及以上相同病原菌感染"
time_window_days: 3
pathogen_filter: "相同菌种"
bed_contact_required: true
min_cases: 2
department_scope: "同一病区"
severity: "high"
```

## 运行测试

```bash
pytest tests/ --verbose --cov=src
```

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |