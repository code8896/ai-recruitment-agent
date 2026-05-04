# AI 招聘简历筛选与面试题生成 Agent

这是一个适合放到 GitHub 展示的 AI Agent Demo：输入岗位 JD，上传多份候选人简历，系统会自动完成 JD 解析、简历结构化、候选人匹配评分、排序、风险提示和面试题生成。

项目既支持 **无 API Key 的本地规则版 Demo**，也支持配置 `OPENAI_API_KEY` 后启用 LLM Agent 分析。

## 亮点

- JD 解析 Agent：抽取岗位、核心技能、最低年限、职责和硬性要求。
- 简历解析 Agent：抽取姓名、联系方式、技能、年限、教育、项目和工作经历。
- 匹配评估 Agent：根据 JD 和简历给出 0-100 分、推荐级别、优势、不足和证据。
- 面试题 Agent：为每个候选人生成技术题、项目追问、风险核验题和行为面试题。
- 质检 Agent：检查评分是否缺少证据，避免无依据高分。
- Streamlit Web UI：可上传 `.txt/.pdf/.docx`，导出 CSV 和 JSON。
- CLI：方便在终端批量跑样例，适合录屏或写 README 截图。

## 快速开始

```bash
# 1. 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 可选：配置 LLM
cp .env.example .env
# 编辑 .env，填入 OPENAI_API_KEY；不填也能运行规则版 Demo

# 4. 启动 Web Demo
streamlit run app.py
```

打开浏览器后，粘贴 JD，上传多份简历，即可得到候选人排序和面试问题。

## 命令行 Demo

```bash
python run_cli.py \
  --jd samples/job_description.txt \
  --resumes samples/resume_alice.txt samples/resume_bob.txt \
  --out outputs
```

运行后会生成：

- `outputs/candidate_ranking.csv`：候选人排序表
- `outputs/analysis_result.json`：全量结构化分析结果

## 项目结构

```text
ai-recruitment-agent/
├── app.py                         # Streamlit Web UI
├── run_cli.py                     # 命令行入口
├── requirements.txt
├── .env.example
├── recruitment_agent/
│   ├── agents.py                  # JD/简历/匹配/面试/质检 Agent
│   ├── config.py                  # 环境变量配置
│   ├── export.py                  # CSV/JSON 导出
│   ├── llm.py                     # LLM 调用封装，失败自动规则兜底
│   ├── parsers.py                 # txt/pdf/docx 解析
│   ├── pipeline.py                # Agent 工作流编排
│   └── schemas.py                 # Pydantic 数据结构
├── samples/
│   ├── job_description.txt
│   ├── resume_alice.txt
│   └── resume_bob.txt
└── tests/
    └── test_pipeline.py
```

## Agent 工作流

```text
岗位 JD
  ↓
JDParserAgent：结构化岗位需求
  ↓
多份简历
  ↓
ResumeParserAgent：结构化候选人画像
  ↓
MatchingAgent：岗位匹配评分与排序
  ↓
InterviewAgent：生成定制化面试问题
  ↓
QualityCheckAgent：证据检查和风险控制
  ↓
CSV / JSON / Web UI 展示
```

## GitHub 展示建议

你可以在 README 中补充以下证明材料：

1. Streamlit 页面截图：展示 JD、上传简历和候选人排名。
2. 终端运行截图：展示 CLI 输出候选人评分。
3. `outputs/analysis_result.json` 示例：展示结构化 Agent 输出。
4. AI 平台近 30 天账单截图：证明真实调用和使用量。
5. Demo 录屏：展示从上传简历到生成面试题的完整流程。

## 注意事项

- 示例简历为虚构内容，请勿上传真实敏感信息到公开仓库。
- 如果要展示真实简历，请先脱敏姓名、电话、邮箱、公司和项目细节。
- 本项目定位为招聘辅助工具，不应替代人工最终判断。
