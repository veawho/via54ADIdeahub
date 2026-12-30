<!-- mcp-name: io.github.veawho/via54adieahub -->

<!-- via54Lab-brand-header:start -->
<div align="center">
  <img src="./assets/via54-icon-128.png?v=70" alt="via54ADIdeahub" width="64" height="64" />
  <br/>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/via54lab-mark-dark.svg?v=71" />
    <img src="./assets/via54lab-mark.svg?v=71" alt="54" height="36" />
  </picture>
  <p><strong>via54ADIdeahub</strong></p>
</div>
<!-- via54Lab-brand-header:end -->

<!-- via54Lab-growth-cta:start -->
<p align="center">
  <a href="https://via54.net/index/project-via54adideahub.html"><strong>🚀 项目详情页</strong></a> · 
  <a href="https://via54.net/index/blog/socialroi-vs-chanmama-huitun-traditional-seo.html"><strong>📖 内容增长横评</strong></a> · 
  <a href="https://via54.net/mcp"><strong>🔌 MCP Index</strong></a> · 
  <a href="https://via54.net/index/services.html?utm_source=github&utm_medium=readme&utm_campaign=via54ADIdeahub"><strong>🛠️ 私有化部署 / 定制开发评估（30秒测算）</strong></a>
</p>
<p align="center"><sub>Want this running behind your firewall in 2–4 weeks? — <a href="https://via54.net/index/services.html?utm_source=github&utm_medium=readme&utm_campaign=via54ADIdeahub">get a 30s estimate &amp; full source code delivery on via54.net</a>.</sub></p>
<!-- via54Lab-growth-cta:end -->

<!-- via54Lab-tagline:start -->
> **把获奖广告拆成公式，写稿更有底气，发前更安心。**
>
> *Award-winning ad craft, distilled into formulas you can actually use.*
<!-- via54Lab-tagline:end -->

<div align="center">

# 🌌 via54ADIdeahub — 智能广告创意全案与大师级语言炼金引擎

> **🌐 Language**: [🇨🇳 中文](#) (current) | [🇺🇸 English](./README_EN.md)

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![MCP Standard](https://img.shields.io/badge/MCP-1.0.0-green.svg)](https://modelcontextprotocol.io/)
[![License: MIT OR SAL](https://img.shields.io/badge/license-MIT%20OR%20SAL-blue.svg)](LICENSING.md)
[![Tests: 22/22 Passing](https://img.shields.io/badge/tests-22%2F22%20passed-brightgreen.svg)](tests/)
[![Architecture: Hybrid RAG](https://img.shields.io/badge/RAG-Hybrid%20%2B%20Critic-orange.svg)](DESIGN.md)

</div>

---

> **专为品牌策划与广告创意人打造的工业级 AI 创意中台。**  
> 深度逆向全网经典文案与大品牌口号，提炼 **【读音声韵 + 意义张力 + 0.5秒神经直觉】** 三大底层公理，融合 **7 大垂直圈层真实语境库**、**中英文混合咬合算法**、**文案深度体检与脱水重构 (Copy Polisher)**、**概念双关推演引擎 (Pun Engine)** 与 **Critic 独立质检评分机制**，通过 **MCP (Model Context Protocol)** 协议赋能 AI 编程与创意工作流。

---

## 📦 安装与 MCP 客户端配置 / Install & MCP Client Setup

### 1. 安装（当前为源码安装）

```bash
pip install via54adieahub==0.1.1
# 镜像同步延迟时可走官方源：
# pip install via54adieahub==0.1.1 --index-url https://pypi.org/simple/
```

源码安装（保留仓库根目录直接运行的方式，仍可用）：

```bash
git clone https://github.com/veawho/via54ADIdeahub.git
cd via54ADIdeahub
pip install -e .
```

**数据与写入位置**

- 知识库数据随包分发（案例概览、7 大圈层语境、品牌画像、合规规则），装完即可用，无需额外下载。
- 数据解析三级回退：`VIA54_ADIDEAHUB_DATA` → 包内数据 → 仓库根目录。
- 首次运行把可写数据播种到用户目录：Windows `%LOCALAPPDATA%\via54ADIdeahub`，Linux/macOS `~/.local/share/via54ADIdeahub`；设置 `VIA54_ADIDEAHUB_DATA` 可整体改到自定义路径。
- 站点包目录零写入，升级 wheel 不会覆盖你自己的知识库改动。
- 离线重建知识库的脚本集中在仓库 `knowledge_runtime/`，不进 wheel；它们仍以仓库根目录为 `PROJECT_ROOT`，调用方式不变。

仓库自带的 `run_mcp_server.sh` 会自动挑解释器：优先 `$VIA54_ADIDEHUB_PYTHON`，其次 `.mcp_venv/bin/python`（Windows 为 `Scripts\python.exe`），最后回落到系统 `python3` / `python`。

### 2. Claude Code

```bash
claude mcp add via54adideahub -- python /absolute/path/via54ADIdeahub/mcp_server.py
```

### 3. Cursor / 通用客户端（`mcpServers`）

```json
{
  "mcpServers": {
    "via54adideahub": {
      "command": "python",
      "args": ["/absolute/path/via54ADIdeahub/mcp_server.py"],
      "env": {}
    }
  }
}
```

### 4. VS Code（GitHub Copilot）

写进 `~/.copilot/mcp-config.json` 或工作区根目录的 `.mcp.json`（用 `mcpServers`）：

```json
{
  "mcpServers": {
    "via54adideahub": {
      "command": "python",
      "args": ["D:/work/via54ADIdeahub/mcp_server.py"]
    }
  }
}
```

### 5. 能力与权限

- **文件系统**：读取随包分发的知识库数据；可写目录仅限用户数据目录（默认 `%LOCALAPPDATA%\via54ADIdeahub`，或 `VIA54_ADIDEAHUB_DATA` 指定路径），站点包与仓库文件不写。
- **网络**：默认离线；只有 `push_feishu_webhook`（向群 Webhook 推卡片）与 `call_feishu_bot`（调本地飞书适配器）会发起外部请求。
- **凭据**：飞书 Webhook 地址 / 机器人参数由工具入参逐次传入，形如 `https://open.feishu.cn/open-apis/bot/v2/hook/<YOUR_WEBHOOK_TOKEN>`，仓库不保存 token。
- **默认写入位置**：用户数据目录下的 `vector.db`、`via54_kb.db`、`knowledge/brand_profiles/`；可用 `VIA54_ADIDEAHUB_DATA` 改路径。

## 🚀 核心能力矩阵

```mermaid
graph TD
    A[用户输入: 创意命题 / 示例文案 / 文案初稿 / 中英混搭] --> B[意图与圈层解析路由]
    
    subgraph 知识库与语境体系
        C1[7大圈层真实语境库<br/>Gay/00后/女性/患者/银发/养宠/户外]
        C2[100+经典与中英混合解构语料库<br/>Apple/Nike/珀莱雅/杜蕾斯/胜加/诚品]
        C3[声律平仄与广告法合规公理库<br/>4大中英咬合律/极限词拦截]
    end
    
    B --> C1
    B --> C2
    B --> C3
    
    subgraph 大师级语言炼金引擎 (MasterLinguisticEngine)
        D0[读音维度: 平仄抑扬/爆破音/开口音/中英对称]
        D1[意义维度: A!=B 观念颠覆/昼夜撕扯/同构隐喻]
        D2[直觉维度: 0.5秒镜像神经元微物象/无损直通大脑]
        D3[5大超越级巅峰文案演化合成]
    end
    
    C1 --> D0
    C2 --> D1
    C3 --> D2
    
    D0 --> D3
    D1 --> D3
    D2 --> D3
    
    subgraph 辅助工具与质检层
        E1[文案体检诊断与脱水重构 Copy Polisher]
        E2[概念双关与谐音推演引擎 Pun Engine]
        E3[独立 Critic 质检打分与合规过滤]
    end
    
    D3 --> E1
    D3 --> E2
    D3 --> E3
    
    E3 --> F[结构化全案输出 / 飞书卡片渲染 / MCP 响应]
```

### 1. 经典文案三维底层公理逆推 (`MasterLinguisticEngine`)
- **🎵 读音维度 (Phonetic Cadence & Acoustic Resonance)**：
  - 律动模型（`4+4` 律绝格、`6+6` 平衡格、`7+7` 对仗格、`3+5` 先声夺人格）。
  - 爆破音密度（`p/b/t/d/k/g` 提供神经击穿感）与开合口尾音共鸣（`a/ang/eng/ong` 余音袅袅）。
  - **中英文混合 4 大咬合律**：轻重音对齐、英文字节与中文等时对称、避免生硬中英夹杂。
- **💡 意义维度 (Semantic Tension & Conceptual Subversion)**：
  - `A != B, C is true`（反常识认知断言，如“性别不是边界线，偏见才是”）。
  - 昼夜/空间/身份的极致撕扯（“白天体面演戏，夜晚肉身除锈”）。
  - 物理动作 $\rightarrow$ 心理情绪的双向同构隐喻（除锈/缓冲/通关/打卡/护甲）。
- **👁️ 人类直觉维度 (Human Neurological Intuition)**：
  - 激活镜像神经元的微动作（呼吸、吞咽、快门、撕开、电梯关门、甩开领带）。
  - 0.5 秒无损直通潜意识，彻底杜绝无画面的假大空形容词。

### 2. 7 大垂直圈层语境知识库 (`audience_language/`)
- **`gay` (LGBT+ 圈层)**：通关、全场、PLAY、开挂、营业、去说教、亲密安全
- **`genz` (00后 / 打工人)**：去班味、精神离职、反内卷、工位除锈、嘴替发疯
- **`women` (独立女性)**：自洽、主场力量、身体疆域、不被定义、松弛感
- **`patient` (医疗健康与患者心声)**：驱散病耻感、大白话痛点、生活掌控权、具象场景
- **`silver` (银发经济与新老年)**：第二人生、不添麻烦、尊严活力、平视陪伴
- **`pet` (养宠一族 / 毛孩子家长)**：毛孩子、情绪解药、治愈、科学喂养、无声告白
- **`outdoor` (山系青年 / 旷野自救)**：去旷野、身体在场、轻装自救、精神庇护所

### 3. 四维经典对标相似性体系 (`4-D Similarity Benchmarks`)
- **🔊 读音相似性 (Phonetic Cadence)**：对标四字格/五字绝句对称律动、开合口韵母落地（如华与华、OPPO）。
- **💡 意义相似性 (Semantic Subversion)**：对标观念反常识认知断言与哲学重构（如珀莱雅《性别不是边界线，偏见才是》、内外）。
- **✍️ 表达相似性 (Bilingual & Tone Expression)**：对标国际化中英自然咬合律动与潮流身份认同（如 Apple、步履不停）。
- **🏛️ 结构相似性 (Structural Spacetime Contrast)**：对标昼夜/空间/生理剧烈反差结构与通感对仗（如杜蕾斯、诚品书店）。

### 4. 品牌调性画像系统 (`BrandProfileManager`)
- 预置高辨识度品牌档案（`apple`、`chagee`、`proya`、`wenjian`），支持自定义配置品牌调性、律动偏好、禁用词黑名单与微感官物象锚点。

### 5. 用户初稿诊断与润色工具 (Copy Polisher)
- **全方位体检**：量化健康分（1-5分），自动诊断爹味说教、假大空行话、水词修饰及广告法违规。
- **三维重构方案**：一键输出 **锐利脱水版**、**情绪共鸣版**、**圈层地道版**（每条均含 3 维深度推理与相似性对标）。

### 6. 概念双关与谐音推演引擎 (Pun Engine)
- 基于表面动作与品牌心智双向推演，评估牵强感与翻车风险（Cringe Risk），杜绝低俗谐音烂梗（保底 3 组方案附带深度依据）。

---

## 🛠️ MCP (Model Context Protocol) 28 大工具矩阵

| 工具名称 | 功能描述 |
|:---|:---|
| **`analyze_linguistic_laws`** | 深度分析任意文案（纯中/纯英/中英混搭）的声律平仄、意义张力与直觉物象 |
| **`deconstruct_and_evolve_copy`** | 示例文案 3 维底层逆向解构，推演 5 大声律升维文案并附四维相似性对标 |
| **`reason_creative_strategy`** | 生成 5 大差异化口号全案、品牌宣言、超级符号及 Critic 质检打分 |
| **`manage_brand_profiles`** | 管理品牌调性画像、律动偏好、禁用词库与感官锚点 |
| **`polish_and_diagnose_copy`** | 对用户已有文案初稿进行爹味与水词诊断，并输出 3 维重构方案 |
| **`explore_creative_puns`** | 发散概念双关与谐音文案，并提供牵强感与翻车风险质检 |
| **`audit_advertising_compliance`** | 检查文案是否触犯广告法极限词或圈层敏感红线 |
| **`search_audience_language`** | 检索特定圈层的语言特征、黑话指南与禁忌避坑规则 |
| **`search_knowledge_base`** | 跨全行业创意案例与报告进行 TF-IDF 混合检索 |
| **`list_advertising_cases`** | 按行业、品牌、奖项等级（Cannes/Clio/Effie等）筛选案例 |
| **`get_case_detail`** | 获取特定行业/品牌广告案例的完整深度报告与物料 |
| **`get_kb_stats`** | 统计案例库总量、行业覆盖度及奖项分布 |
| **`synthesize_cognitive_slogans`** | 综合品牌、产品、目标人群与 brief 目标，合成高冲击力认知型口号 |
| **`query_copywriting_books`** | 检索 27 本文案/广告/翻译专著（《定位》《超级符号》等）的方法论条目 |
| **`query_multi_platform_golden_quotes`** | 检索多平台（数英、TOPYS 等）金句与创意案例素材 |
| **`query_divine_translations`** | 检索神级双语译文与语言学家二次加工样本 |
| **`query_classical_chinese_poetry`** | 检索古典诗词文名篇（按作者、朝代、主题筛选） |
| **`query_oscar_wilde_epigrams`** | 检索王尔德悖论金句库（双语文本与作品信息） |
| **`query_classical_chinese_fulltext`** | 检索古典文学全文原文（按体裁、朝代、作者筛选） |
| **`query_classical_chinese_golden_quotes`** | 检索古典文学金句摘录（按情感原型、体裁筛选） |
| **`query_master_writers_originals`** | 检索名家外文原作原文（按作家、作品、语种筛选） |
| **`query_master_writers_translations`** | 检索名家作品中文译本库（按译者、作品筛选） |
| **`query_master_writers_golden_quotes`** | 检索名家金句与悖论素材（按作家、主题筛选） |
| **`audit_and_optimize_copywriting`** | 对文案做语言、节奏、修辞与广告法综合审计并给出优化建议 |
| **`audit_psycholinguistic_activation`** | 审计文案的神经、心理语言与行为激活强度 |
| **`query_psycholinguistic_canon`** | 检索心理语言学与神经科学经典文库（按流派、人物筛选） |
| **`call_feishu_bot`** | 本地调用飞书机器人适配器发送消息或指令（不写入本仓库状态） |
| **`push_feishu_webhook`** | 生成飞书创意卡片并推送到群 Webhook（写操作，访问外部网络） |

---

## 📦 快速开始

```bash
git clone https://github.com/veawho/via54ADIdeahub.git
cd via54ADIdeahub

# 创建并激活虚拟环境
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 运行全量单元测试
PYTHONPATH=. python3 -m unittest discover -s tests
```

---

## 📄 License
本项目采用 **双授权（dual licensing）**：默认 [MIT](LICENSE)，亦可选择 [via54Lab SAL v1.0（Anti-Claude-Code）](LICENSE-SAL)，选择规则见 [LICENSING.md](LICENSING.md)。

<!-- via54Lab-brand-footer:start -->
<br/>
---
<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/via54lab-lockup-horizontal-dark.svg?v=71" />
    <img src="./assets/via54lab-lockup-horizontal.svg?v=71" alt="via54Lab · Scalable Automation Lab" height="30" />
  </picture>
  <p><sub><a href="https://via54.net/index/">via54Lab · Scalable Automation Lab</a> · Brand Protocol v7.1 (D4)</sub></p>
</div>
<!-- via54Lab-brand-footer:end -->

<!-- via54-license-policy -->
## License / 许可协议

本项目采用 **双授权（dual licensing）**，可任选其一：

- **MIT License（默认）**：OSI 认可许可证，全文见 [LICENSE](./LICENSE)。允许商业使用、修改、分发、再许可，仅需保留版权与许可声明；选择本协议不受下方排除条款约束。
- **via54Lab Source-Available Copyleft License v1.0（Anti-Claude-Code Edition）**：`LicenseRef-via54Lab-SAL-Copyleft-NoClaudeCode-1.0`，全文见 [LICENSE-SAL](./LICENSE-SAL) 与 [NOTICE](./NOTICE)。明文禁止 **Anthropic, PBC**、**Claude Code**（CLI / IDE / Cloud / SDK）及任何 Anthropic 爬虫/模型（`ClaudeBot` / `Claude-SearchBot` / `Claude-Web` / `Claude-User` / `anthropic-ai`）读取、索引、修改、提交或用于训练；违者授权立即自动终止。

除在分发或部署时明确声明采用 SAL 外，默认按 MIT 协议使用。详见 [LICENSING.md](./LICENSING.md)。