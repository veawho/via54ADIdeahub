#!/usr/bin/env python3
"""
via54ADIdeahub MCP Server
Wraps the via54ADIdeahub knowledge base (RAG search + advertising case data)
as an MCP (Model Context Protocol) server for TRAE integration.

Tools exposed:
  - search_knowledge_base: TF-IDF RAG search across creative case reports
  - list_advertising_cases: List/filter advertising cases by industry, brand, award
  - get_case_detail: Get full details of a specific case
  - get_kb_stats: Knowledge base overview statistics

Transport: stdio (JSON-RPC 2.0 over stdin/stdout)
"""

import sys
import os
import json
import re
import sqlite3
from pathlib import Path

# Ensure the module directory is on sys.path so we can import via54_rag
SRC_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC_ROOT))

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations


# ── Paths（三级回退）──────────────────────────────────
# ① 环境变量 VIA54_ADIDEAHUB_DATA 指定的数据根目录
# ② 随包分发的数据目录（pip install 场景，via54adieahub_data 子包）
# ③ 仓库根目录（源码直接运行场景）
def _fallback_paths() -> dict:
    """via54adieahub_data 不可用时的兜底解析（环境变量 / 仓库根目录）。"""
    env = os.environ.get("VIA54_ADIDEAHUB_DATA")
    if env and env.strip():
        base = Path(env).expanduser()
        ad = base / "AD_CASES_KB"
        if not ad.is_dir():
            ad = base / "docs" / "AD_CASES_KB"
        bundle = base / "via54_kb_okf_bundle"
        if not bundle.is_dir():
            bundle = base / "kb_okf_bundle"
        return {"source": "env", "root": base, "ad_cases_kb": ad,
                "okf_bundle": bundle, "writable": base}
    return {"source": "source", "root": SRC_ROOT,
            "ad_cases_kb": SRC_ROOT / "docs" / "AD_CASES_KB",
            "okf_bundle": SRC_ROOT / "via54_kb_okf_bundle",
            "writable": Path.home() / ".via54ADIdeahub"}


try:  # 随包数据子包（pip install 场景）
    from via54adieahub_data import resolve_data_dirs as _resolve_data_dirs

    _PATHS = _resolve_data_dirs()
except Exception:  # 老版本检出或包装缺失时退化为仓库根目录布局
    _PATHS = _fallback_paths()

_DATA_SOURCE = _PATHS["source"]
DATA_ROOT = Path(_PATHS["root"])          # 只读知识库数据根
DATA_WRITE_DIR = Path(_PATHS["writable"])  # 可写目录（向量库 / 本地 KB 数据库）
KB_CASES_DIR = Path(_PATHS["ad_cases_kb"]) / "05_CASES" / "By_Industry"
BUNDLE_DIR = Path(_PATHS["okf_bundle"])
RAG_DB_PATH = DATA_WRITE_DIR / "vector.db"
KB_DB_PATH = DATA_WRITE_DIR / "via54_kb.db"
PROJECT_ROOT = SRC_ROOT  # 兼容旧引用：仅表示本模块所在目录

try:  # 可写目录必须存在，否则 sqlite 建库失败
    DATA_WRITE_DIR.mkdir(parents=True, exist_ok=True)
except OSError:
    pass


def _rel(target) -> str:
    """相对只读数据根的可读路径；跨根时退回绝对路径。"""
    try:
        return str(Path(target).relative_to(DATA_ROOT))
    except ValueError:
        return str(target)

# ── MCP Server ────────────────────────────────────────
mcp = MCPServer(
    name="via54ADIdeahub",
    title="via54ADIdeahub Knowledge Base",
    description="Advertising & medical communication creative case knowledge base with RAG search",
    version="1.0.0",
)


# ── Tool: search_knowledge_base ───────────────────────
@mcp.tool(
    title="创意案例RAG检索",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def search_knowledge_base(query: str, top_k: int = 5) -> str:
    """Search the via54ADIdeahub RAG knowledge base with TF-IDF cosine similarity across advertising and medical-communication creative case reports, covering case overviews, deep reports, creative materials and video lists. 'query' accepts Chinese or English search text and 'top_k' caps the number of results returned. Returns a JSON string where each hit carries score, title, doc and text snippet.

    中文：以 TF-IDF 余弦相似度在 via54ADIdeahub RAG 知识库中检索广告与医药传播创意案例报告，覆盖案例综述、深度报告、创意物料与视频清单。query 支持中英文检索词，top_k 控制返回条数上限。返回 JSON 字符串，每条命中含 score、title、doc 与文本片段。
    """
    try:
        from via54_rag import search as rag_search
        results = rag_search(query, top_k=top_k)
        if not results:
            return json.dumps({"message": f"No results found for '{query}'", "results": []}, ensure_ascii=False)
        # Clean up results for MCP response
        clean = []
        for r in results:
            clean.append({
                "score": r.get("score", 0),
                "title": r.get("title", ""),
                "doc": r.get("doc", ""),
                "text": r.get("text", "")[:500],
                "source": r.get("source", "local"),
            })
        return json.dumps({"query": query, "count": len(clean), "results": clean}, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: list_advertising_cases ──────────────────────
@mcp.tool(
    title="广告案例列表筛选",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def list_advertising_cases(
    industry: str = "",
    brand: str = "",
    award: str = "",
    keyword: str = "",
    limit: int = 50,
) -> str:
    """List advertising creative cases from the via54ADIdeahub knowledge base, filtered by industry, brand, award or keyword; cases are organised as industry > brand > case_name with award tiers such as Cannes, Clio, Effie and OneShow. Typical industry values are 'Food_Beverage', 'Technology' and 'Beauty_Personal_Care', typical brands are 'Apple', 'Coca-Cola' and 'Dove', and typical awards are 'Cannes', 'Clio', 'Effie' and 'OneShow'. 'limit' caps the number of rows returned. Returns a JSON string with the total count, the applied filters and the matching cases.

    中文：按行业、品牌、奖项或关键词筛选知识库中的广告创意案例，案例按 行业 > 品牌 > 案例名 组织，并带戛纳、Clio、艾菲、OneShow 等奖项层级。常见行业取值如 'Food_Beverage'、'Technology'、'Beauty_Personal_Care'，常见品牌如 'Apple'、'Coca-Cola'、'Dove'，常见奖项如 'Cannes'、'Clio'、'Effie'、'OneShow'。limit 控制返回条数。返回 JSON 字符串，含总数、生效的筛选条件与匹配案例。
    """
    try:
        results = _scan_cases(industry, brand, award, keyword, limit)
        return json.dumps({
            "total": len(results),
            "filters": {"industry": industry, "brand": brand, "award": award, "keyword": keyword},
            "cases": results,
        }, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: get_case_detail ─────────────────────────────
@mcp.tool(
    title="案例详情读取",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def get_case_detail(industry: str, brand: str, case_name: str) -> str:
    """Get the full details of one advertising case: 'industry', 'brand' and 'case_name' locate the case, and the tool returns its overview, deep report, creative materials and video list from both the OKF bundle and the AD_CASES_KB directory. Returns a JSON string with the case file contents, or the checked paths when nothing is found.

    中文：获取单个广告案例的完整资料：通过 industry、brand、case_name 定位案例，从 OKF bundle 与 AD_CASES_KB 目录返回案例综述、深度报告、创意物料与视频清单。返回 JSON 字符串，含案例文件内容；未命中时返回已检查的路径。
    """
    try:
        # Try bundle directory first (OKF bundle format)
        case_key = f"{brand}_{case_name}" if not case_name.startswith(brand) else case_name
        case_files = {}

        # Search in bundle subdirectories
        for subdir in ["case_overviews", "case_studies", "creatives", "videos", "folder_readmes"]:
            d = BUNDLE_DIR / subdir
            if d.exists():
                for f in d.iterdir():
                    if case_name.lower() in f.name.lower() or brand.lower() in f.name.lower():
                        try:
                            content = f.read_text(encoding="utf-8", errors="ignore")
                            case_files[f"{subdir}/{f.name}"] = content[:2000]
                        except Exception:
                            pass

        # Also check the AD_CASES_KB directory
        case_path = KB_CASES_DIR / industry / brand / case_name
        if case_path.exists():
            for f in sorted(case_path.iterdir()):
                if f.is_file() and f.suffix == ".md":
                    try:
                        content = f.read_text(encoding="utf-8", errors="ignore")
                        case_files[f.name] = content[:2000]
                    except Exception:
                        pass

        if not case_files:
            return json.dumps({
                "message": f"No files found for industry={industry}, brand={brand}, case={case_name}",
                "checked_paths": [
                    str(BUNDLE_DIR),
                    str(case_path),
                ],
            }, ensure_ascii=False)

        return json.dumps({
            "industry": industry,
            "brand": brand,
            "case_name": case_name,
            "files": case_files,
        }, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: get_kb_stats ────────────────────────────────
@mcp.tool(
    title="知识库统计概览",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def get_kb_stats() -> str:
    """Get overview statistics of the via54ADIdeahub knowledge base: total cases, industries, brands, breakdowns by industry and award, bundle case file counts, and whether the RAG and KB databases exist. Returns a JSON string with the statistics.

    中文：获取 via54ADIdeahub 知识库总览统计：案例总数、行业数、品牌数、按行业与奖项的分布、bundle 案例文件数，以及 RAG 库与 KB 库是否存在。返回 JSON 字符串形式的统计结果。
    """
    try:
        cases = _scan_cases(limit=1000)
        industries = {}
        brands = {}
        awards = {}

        for c in cases:
            ind = c.get("industry", "Unknown")
            industries[ind] = industries.get(ind, 0) + 1
            br = c.get("brand", "Unknown")
            brands[br] = brands.get(br, 0) + 1
            aw = c.get("award")
            if aw:
                awards[aw] = awards.get(aw, 0) + 1

        # Also check bundle directory
        bundle_cases = []
        for subdir in ["case_overviews"]:
            d = BUNDLE_DIR / subdir
            if d.exists():
                bundle_cases = list(d.iterdir())

        # Check RAG database
        rag_db_path = RAG_DB_PATH
        kb_db_path = KB_DB_PATH

        return json.dumps({
            "total_cases": len(cases),
            "industries": len(industries),
            "brands": len(brands),
            "awards": len(awards),
            "by_industry": dict(sorted(industries.items(), key=lambda x: -x[1])),
            "by_award": dict(sorted(awards.items(), key=lambda x: -x[1])),
            "bundle_case_files": len(bundle_cases),
            "rag_db_exists": rag_db_path.exists(),
            "kb_db_exists": kb_db_path.exists(),
            "project_path": str(PROJECT_ROOT),
            "data_source": _DATA_SOURCE,
            "data_root": str(DATA_ROOT),
            "write_dir": str(DATA_WRITE_DIR),
        }, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Helper: scan cases ────────────────────────────────
def _scan_cases(
    industry: str = "",
    brand: str = "",
    award: str = "",
    keyword: str = "",
    limit: int = 50,
) -> list:
    """Scan the case directories and return matching cases."""
    cases = []

    # Scan AD_CASES_KB directory if it exists
    if KB_CASES_DIR.exists():
        for ind_dir in sorted(KB_CASES_DIR.iterdir()):
            if not ind_dir.is_dir() or ind_dir.name == "Unknown":
                continue
            if industry and ind_dir.name != industry:
                continue
            for brand_dir in sorted(ind_dir.iterdir()):
                if not brand_dir.is_dir():
                    continue
                if brand and brand.lower() not in brand_dir.name.lower():
                    continue
                for case_dir in sorted(brand_dir.iterdir()):
                    if not case_dir.is_dir():
                        continue
                    case_name = case_dir.name
                    if keyword and keyword.lower() not in case_name.lower():
                        continue

                    case_data = {
                        "industry": ind_dir.name,
                        "brand": brand_dir.name,
                        "case_name": case_name,
                        "path": _rel(case_dir),
                    }

                    # Extract award from case name
                    m = re.search(r"_(Cannes|Clio|Effie|D&AD|OneShow|Webby|LIA)_", case_name)
                    if m:
                        case_data["award"] = m.group(1)
                    if award and case_data.get("award", "").lower() != award.lower():
                        continue

                    # Check for files
                    files = {f.name for f in case_dir.iterdir() if f.is_file()}
                    case_data["files"] = sorted(files)

                    cases.append(case_data)
                    if len(cases) >= limit:
                        return cases

    # Also scan bundle directory for case overviews
    if not cases and BUNDLE_DIR.exists():
        overview_dir = BUNDLE_DIR / "case_overviews"
        if overview_dir.exists():
            for f in sorted(overview_dir.iterdir()):
                if not f.is_file():
                    continue
                name = f.name
                if keyword and keyword.lower() not in name.lower():
                    continue
                parts = name.split("_")
                case_brand = parts[0] if parts else "Unknown"
                if brand and brand.lower() not in case_brand.lower():
                    continue
                cases.append({
                    "industry": "",
                    "brand": case_brand,
                    "case_name": name.replace("_00_案例概述.md", ""),
                    "path": _rel(f),
                    "source": "bundle",
                })
                if len(cases) >= limit:
                    return cases

    return cases


# ── Tool: search_audience_language ────────────────────
@mcp.tool(
    title="亚文化语言规范查询",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def search_audience_language(audience_type: str = "gay", keyword: str = "") -> str:
    """Retrieve subculture language guidelines for an audience type, including authentic vocabulary, tone guidelines and taboos. 'audience_type' selects the subculture key ('gay', 'genz', 'women', 'patient', 'default') and 'keyword' optionally filters or locates a term inside the guidelines. Returns a JSON string with the subculture name, tags, core keywords and markdown guidelines.

    中文：检索指定人群亚文化的语言规范，含真实语汇、语气指引与禁忌。audience_type 选择亚文化键（'gay'、'genz'、'women'、'patient'、'default'），keyword 可选，用于在规范中筛选或定位词条。返回 JSON 字符串，含亚文化名称、标签、核心关键词与 markdown 规范正文。
    """
    try:
        from agents.creative_reasoner import CreativeReasoner
        reasoner = CreativeReasoner()
        ctx = reasoner.get_audience_context(audience_type)
        if keyword and keyword not in ctx.get("guidelines_markdown", ""):
            ctx["keyword_match"] = False
            ctx["keyword_note"] = f"Keyword '{keyword}' not explicitly in glossary, refer to subculture tone guidelines."
        elif keyword:
            ctx["keyword_match"] = True

        return json.dumps(ctx, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: reason_creative_strategy ──────────────────────
@mcp.tool(
    title="创意策略生成",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def reason_creative_strategy(
    brand: str,
    product: str,
    target_audience: str,
    brief_goal: str,
    audience_type: str = "default",
    style_preference: str = "5大差异化全流派",
    version_count: int = 5,
    emotion_check: bool = True,
) -> str:
    """Generate high-impact creative strategies and five distinct slogan options using 2024-2026 Chinese benchmark cases and an independent Critic evaluation. 'brand' is the brand name (e.g. '霸王茶姬', '稳健伙伴', '某医药品牌'), 'product' the product description and core features, 'target_audience' the audience profile (e.g. '00后打工人', '都市青年群体', '慢病患者'), 'brief_goal' the campaign objective and the challenge to overcome, 'audience_type' the target subculture ('gay', 'genz', 'women', 'patient', 'default'), 'style_preference' the tone and meme style (e.g. '5大差异化全流派', '去班味+嘴替', '新中式'), 'version_count' the number of distinct options (default 5, up to 5) and 'emotion_check' the independent Critic review and quality scoring (default True). Returns a JSON string with the complete creative reasoning, the slogan versions with their Critic evaluations, and Feishu card markdown.

    中文：基于 2024-2026 年中文标杆案例与独立 Critic 评审，生成高影响力创意策略与 5 个差异化口号方案。brand 为品牌名（如「霸王茶姬」「稳健伙伴」「某医药品牌」），product 为产品描述与核心卖点，target_audience 为受众画像（如「00后打工人」「都市青年群体」「慢病患者」），brief_goal 为传播目标与待攻克的挑战，audience_type 为目标亚文化（'gay'、'genz'、'women'、'patient'、'default'），style_preference 为语气与梗风格（如「5大差异化全流派」「去班味+嘴替」「新中式」），version_count 为输出方案数（默认 5，最多 5），emotion_check 控制是否开启独立 Critic 评审与质量打分（默认 True）。返回 JSON 字符串，含完整创意推演、5 个口号版本及 Critic 评分，并附飞书卡片 markdown。
    """
    try:
        from agents.creative_reasoner import CreativeReasoner
        reasoner = CreativeReasoner()
        strategy = reasoner.generate_creative_strategy(
            brand=brand,
            product=product,
            target_audience=target_audience,
            brief_goal=brief_goal,
            audience_type=audience_type,
            style_preference=style_preference,
            version_count=version_count,
            enable_critic=emotion_check,
        )
        strategy["markdown_card"] = reasoner.render_feishu_card(strategy)
        return json.dumps(strategy, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: polish_and_diagnose_copy ────────────────────
@mcp.tool(
    title="文案诊断与润色",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def polish_and_diagnose_copy(
    draft_text: str,
    target_audience: str,
    brand: str = "",
    audience_type: str = "default",
) -> str:
    """Diagnose a draft copy or slogan for preachiness, buzzwords and filler words, then rewrite it in three distinct styles. 'draft_text' is the draft, 'target_audience' and 'audience_type' set the audience context, and 'brand' is optional. Returns a JSON string with the diagnostic breakdown, health score, three rewritten options and a Feishu card.

    中文：诊断草稿文案或口号的爹味、网络黑话与注水词，并给出 3 种差异化改写。draft_text 为原稿，target_audience 与 audience_type 设定受众语境，brand 可选。返回 JSON 字符串，含诊断拆解、健康分、3 个改写版本与飞书卡片。
    """
    try:
        from agents.copy_polisher import CopyPolisher
        polisher = CopyPolisher()
        result = polisher.polish_copy(
            draft=draft_text,
            target_audience=target_audience,
            brand=brand,
            audience_type=audience_type,
        )
        result["markdown_card"] = polisher.render_polishing_card(result)
        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: explore_creative_puns ────────────────────────
@mcp.tool(
    title="双关谐音梗生成",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def explore_creative_puns(
    brand: str,
    product: str,
    core_benefit: str,
    audience_type: str = "default",
) -> str:
    """Generate high-quality double entendres and evaluate their cringe risk through conceptual and phonetic pairing. 'brand', 'product' and 'core_benefit' define the subject, and 'audience_type' selects the subculture. Returns a JSON string with structured pun proposals, phonetic pairs and benchmark references.

    中文：通过概念配对与谐音配对生成高质量双关，并评估其尴尬风险。brand、product、core_benefit 定义主题，audience_type 选择亚文化。返回 JSON 字符串，含结构化双关方案、谐音配对与标杆参考。
    """
    try:
        from agents.pun_engine import PunEngine
        engine = PunEngine()
        result = engine.generate_pun_concepts(
            brand=brand,
            product=product,
            core_benefit=core_benefit,
            audience_type=audience_type,
        )
        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: audit_advertising_compliance ─────────────────
@mcp.tool(
    title="广告合规审查",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def audit_advertising_compliance(
    text: str,
    audience_type: str = "default",
) -> str:
    """Audit copy text against Chinese advertising law absolute terms and subculture taboos. 'text' is the copy under audit and 'audience_type' selects the subculture taboo list. Returns a JSON string with the violations found, risk ratings and suggested replacement terms.

    中文：依据中国广告法绝对化用语与亚文化禁忌审查文案。text 为待审文案，audience_type 选择对应亚文化禁忌表。返回 JSON 字符串，含违规项、风险等级与替换建议。
    """
    try:
        from agents.copy_polisher import CopyPolisher
        polisher = CopyPolisher()
        violations = polisher.audit_compliance(text=text, audience_type=audience_type)
        return json.dumps({
            "is_compliant": len(violations) == 0,
            "violations_count": len(violations),
            "violations": violations
        }, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: deconstruct_and_evolve_copy ─────────────────
@mcp.tool(
    title="标杆文案拆解进化",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def deconstruct_and_evolve_copy(
    exemplar_copy: str,
    brand: str,
    product: str,
    target_audience: str,
    audience_type: str = "default",
) -> str:
    """Deeply reverse-engineer why an exemplar benchmark copy works — tension, phonetic cadence and human intuition — and evolve five superior alternatives. 'exemplar_copy' is the reference copy, 'brand', 'product' and 'target_audience' set the target context, and 'audience_type' selects the subculture. Returns a JSON string with the four-dimensional deconstruction, five evolved alternatives with phonetic scores and a Feishu card.

    中文：深度拆解标杆文案生效的原因（张力、声律节奏、直觉机制），并进化出 5 个更优方案。exemplar_copy 为参考文案，brand、product、target_audience 设定目标语境，audience_type 选择亚文化。返回 JSON 字符串，含四维拆解、5 个带声律评分的进化方案与飞书卡片。
    """
    try:
        from agents.exemplar_reasoner import ExemplarReasoner
        engine = ExemplarReasoner()
        result = engine.evolve_beyond_exemplar(
            exemplar_copy=exemplar_copy,
            brand=brand,
            product=product,
            target_audience=target_audience,
            audience_type=audience_type,
        )
        result["markdown_card"] = engine.render_evolution_card(result)
        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: analyze_linguistic_laws ─────────────────────
@mcp.tool(
    title="语言规律分析",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def analyze_linguistic_laws(
    copy_text: str,
) -> str:
    """Analyze the phonetic cadence, semantic tension and human intuition mechanisms of any copy, supporting Chinese, English and bilingual hybrids. 'copy_text' is the copy or slogan to analyze. Returns a JSON string with three-dimensional scores (sound, meaning, intuition), an acoustic breakdown and a linguistic summary.

    中文：分析任意文案的声律节奏、语义张力与直觉机制，支持中文、英文及中英混排。copy_text 为待分析文案或口号。返回 JSON 字符串，含声音、意义、直觉三维评分、声学拆解与语言学总结。
    """
    try:
        from agents.master_linguistic_engine import MasterLinguisticEngine
        engine = MasterLinguisticEngine()
        result = engine.deep_reverse_engineer(copy_text)
        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: manage_brand_profiles ──────────────────────
@mcp.tool(
    title="品牌档案管理",
    annotations=ToolAnnotations(
        readOnlyHint=False,
        destructiveHint=True,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def manage_brand_profiles(
    action: str = "list",
    brand_id: str = "",
    profile_json: str = "",
) -> str:
    """Manage brand tone-of-voice profiles, forbidden words and rhythm preferences. 'action' is 'list' (all profiles), 'get' (one profile by brand_id) or 'save' (create or overwrite a profile); 'brand_id' identifies the brand and 'profile_json' carries the payload for 'save'. Saving overwrites the stored profile file. Returns a JSON string with the profile data or the profile list.

    中文：管理品牌语气人设档案、禁用词与节奏偏好。action 取 'list'（全部档案）、'get'（按 brand_id 取单个）或 'save'（新建或覆盖档案）；brand_id 指定品牌标识，profile_json 为 'save' 的内容。保存会覆盖已存储的档案文件。返回 JSON 字符串，含档案数据或档案列表。
    """
    try:
        from agents.brand_profile_manager import BrandProfileManager
        mgr = BrandProfileManager()
        if action == "list":
            profiles = mgr.list_profiles()
            return json.dumps({"total": len(profiles), "profiles": profiles}, ensure_ascii=False, indent=2)
        elif action == "get":
            if not brand_id:
                return json.dumps({"error": "brand_id is required for 'get' action"}, ensure_ascii=False)
            profile = mgr.get_profile(brand_id)
            return json.dumps(profile, ensure_ascii=False, indent=2)
        elif action == "save":
            if not profile_json:
                return json.dumps({"error": "profile_json is required for 'save' action"}, ensure_ascii=False)
            data = json.loads(profile_json)
            saved_id = mgr.save_profile(data)
            return json.dumps({"status": "success", "saved_brand_id": saved_id}, ensure_ascii=False)
        else:
            return json.dumps({"error": f"Unknown action '{action}'"}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: synthesize_cognitive_slogans ────────────────
@mcp.tool(
    title="认知口号合成",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def synthesize_cognitive_slogans(
    brand: str,
    product: str,
    target_audience: str,
    brief_goal: str,
    audience_type: str = "default",
) -> str:
    """Synthesize high-impact slogans via Eugene Schwartz awareness-stage detection, 16 universal cognitive angles and Ping-Ze cadence reflection. Inputs are 'brand' (e.g. '仰望', '观夏', '珀莱雅', '某某品牌'), 'product' (product description and core features), 'target_audience' (audience profile), 'brief_goal' (campaign objective and challenge) and the optional 'audience_type' ('default', 'genz', 'women', 'patient', 'gay'). Returns a JSON string with the awareness stage detection, slogans synthesized across the universal angles, acoustic cadence scores and a self-correction reflection audit.

    中文：结合尤金·舒瓦茨认知阶段判定、16 个通用认知角度与平仄节奏回响，合成高影响力口号。输入为 brand（如「仰望」「观夏」「珀莱雅」「某某品牌」）、product（产品描述与核心卖点）、target_audience（受众画像）、brief_goal（传播目标与挑战）及可选的 audience_type（'default'、'genz'、'women'、'patient'、'gay'）。返回 JSON 字符串，含认知阶段判定、跨通用角度合成的口号、声律节奏评分与自我纠正回响审计。
    """
    try:
        from agents.rhetorical_alchemy_synthesizer import RhetoricalAlchemySynthesizer
        from agents.creative_reasoner import CreativeReasoner
        reasoner = CreativeReasoner()
        benchmarks = reasoner.retrieve_benchmarks(f"{product} {target_audience}", top_k=3)
        synthesizer = RhetoricalAlchemySynthesizer()
        
        stage_info = synthesizer.detect_awareness_stage(brief_goal, target_audience)
        slogans = synthesizer.synthesize_slogans_with_reflection(
            brand=brand,
            product=product,
            target_audience=target_audience,
            brief_goal=brief_goal,
            benchmarks=benchmarks,
            audience_type=audience_type
        )
        return json.dumps({
            "brand": brand,
            "product": product,
            "target_audience": target_audience,
            "brief_goal": brief_goal,
            "detected_awareness_stage": stage_info,
            "slogans": slogans
        }, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: query_copywriting_books ─────────────────────
@mcp.tool(
    title="文案专著检索",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def query_copywriting_books(keyword: str = "", book_id: str = "") -> str:
    """Query 27 masterclass copywriting, advertising and translation books (e.g. 《定位》, 《小强广告100招》, 《超级符号》, 《聚焦》, 《影响力》, 《文学翻译谈》, 《余光中谈翻译》, 《钱钟书论翻译》). 'keyword' searches author, theory or school and 'book_id' selects an exact book identifier. Returns a JSON string with matching books, thinking paradigms, writing methods, classic cases and algorithmic heuristics.

    中文：检索 27 部经典文案、广告与翻译专著（如《定位》《小强广告100招》《超级符号》《聚焦》《影响力》《文学翻译谈》《余光中谈翻译》《钱钟书论翻译》）。keyword 检索作者、理论或流派，book_id 精确指定书籍标识。返回 JSON 字符串，含匹配书籍、思维范式、写作方法、经典案例与算法化经验法则。
    """
    try:
        import sqlite3
        db_path = KB_DB_PATH
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        if book_id:
            cursor.execute("SELECT * FROM copywriting_methodologies WHERE book_id = ?", (book_id,))
        elif keyword:
            like_kw = f"%{keyword}%"
            cursor.execute("""
                SELECT * FROM copywriting_methodologies
                WHERE title LIKE ? OR author LIKE ? OR school LIKE ? OR core_theory LIKE ?
            """, (like_kw, like_kw, like_kw, like_kw))
        else:
            cursor.execute("SELECT * FROM copywriting_methodologies")

        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        # Parse JSON fields
        for r in rows:
            for f in ["strategy_framework_json", "writing_methods_json", "classic_golden_cases_json", "algorithmic_heuristics_json"]:
                if f in r and isinstance(r[f], str):
                    try:
                        r[f.replace("_json", "")] = json.loads(r[f])
                    except Exception:
                        pass

        return json.dumps({"total": len(rows), "books": rows}, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: query_multi_platform_golden_quotes ──────────
@mcp.tool(
    title="多平台金句检索",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def query_multi_platform_golden_quotes(
    platform: str = "",
    quote_type: str = "",
    keyword: str = ""
) -> str:
    """Query multi-platform golden quotes and stunts across Digitaling, TOPYS, Adquan, Meihua and SocialBeta/Pangjing. 'platform' filters the source site ('数英网', '顶尖文案', '广告门', '梅花网', '胖鲸'), 'quote_type' filters the content type and 'keyword' searches headline, brand or core insight. Returns a JSON string with matched quotes, campaigns, book methodology annotations and event stunts.

    中文：检索数英网、顶尖文案、广告门、梅花网、胖鲸等平台的金句与营销事件。platform 限定平台（'数英网'、'顶尖文案'、'广告门'、'梅花网'、'胖鲸'），quote_type 限定内容类型，keyword 在标题、品牌或核心洞察中检索。返回 JSON 字符串，含匹配金句、传播战役、书系方法论注解与事件营销案例。
    """
    try:
        import sqlite3
        db_path = KB_DB_PATH
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query_sql = "SELECT * FROM golden_quotes_and_stunts WHERE 1=1"
        params = []

        if platform:
            query_sql += " AND source_platform LIKE ?"
            params.append(f"%{platform}%")
        if quote_type:
            query_sql += " AND quote_type LIKE ?"
            params.append(f"%{quote_type}%")
        if keyword:
            query_sql += " AND (headline_or_quote LIKE ? OR brand LIKE ? OR sub_text LIKE ? OR matched_book_methodology LIKE ?)"
            params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])

        cursor.execute(query_sql, params)
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        return json.dumps({"total": len(rows), "quotes": rows}, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: query_divine_translations ───────────────────
@mcp.tool(
    title="神级译文检索",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def query_divine_translations(
    keyword: str = "",
    category: str = "",
    translator: str = ""
) -> str:
    """Query canonical god-tier bilingual translations and secondary linguistic reconstruction benchmarks, such as '心有猛虎，细嗅蔷薇' (余光中), '生如夏花之绚烂，死如秋叶之静美' (郑振铎), '浮世三千，吾爱有三' (古风重构), '相聚有时，后会无期' and '与你年轻的时候相比，我更爱你现在备受摧残的面容' (王道乾). 'keyword' searches translation, original text, mechanism or copywriting insight, 'category' filters the category and 'translator' filters the translator. Returns a JSON string with bilingual texts, mechanisms and copywriting insights.

    中文：检索经典神级双语译文与二次语言重构标杆，如「心有猛虎，细嗅蔷薇」（余光中）、「生如夏花之绚烂，死如秋叶之静美」（郑振铎）、「浮世三千，吾爱有三」（古风重构）、「相聚有时，后会无期」、「与你年轻的时候相比，我更爱你现在备受摧残的面容」（王道乾）等。keyword 检索译文、原文、机制或文案洞察，category 限定类别，translator 限定译者。返回 JSON 字符串，含双语文本、转化机制与文案洞察。
    """
    try:
        import sqlite3
        db_path = KB_DB_PATH
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query_sql = "SELECT * FROM divine_translations WHERE 1=1"
        params = []
        if category:
            query_sql += " AND category LIKE ?"
            params.append(f"%{category}%")
        if translator:
            query_sql += " AND translator LIKE ?"
            params.append(f"%{translator}%")
        if keyword:
            query_sql += " AND (divine_translation LIKE ? OR original_text LIKE ? OR reconstruction_mechanism LIKE ? OR copywriting_insight LIKE ?)"
            params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])

        query_sql += " ORDER BY id ASC"
        cursor.execute(query_sql, params)
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        return json.dumps({"total": len(rows), "translations": rows}, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: query_classical_chinese_poetry ──────────────
@mcp.tool(
    title="古典诗词名篇检索",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def query_classical_chinese_poetry(
    keyword: str = "",
    author: str = "",
    dynasty: str = "",
    theme: str = ""
) -> str:
    """Query the canonical Classical Chinese poetry and prose masterpiece library, with full texts, golden lines, rhetorical mechanisms and modern brand copywriting applications (e.g. 苏轼《定风波》《赤壁赋》, 李白《将进酒》, 庄子《逍遥游》, 陶渊明《饮酒》, 辛弃疾《青玉案》, 王羲之《兰亭集序》, 范仲淹《岳阳楼记》, 张岱《湖心亭看雪》). 'keyword' searches title, golden lines, full text or copywriting application, 'author' filters the author (e.g. '苏轼', '李白', '庄子', '陶渊明', '辛弃疾', '王羲之'), 'dynasty' the dynasty (e.g. '唐代', '宋代', '先秦', '魏晋', '明清') and 'theme' the emotional archetype (e.g. '豁达超脱', '宇宙意识', '极致自信', '极简孤雅', '家国大任'). Returns a JSON string with the full texts, rhetorical analyses and copywriting application passwords.

    中文：检索中国古典诗词与千古名篇库，含全文、金句、修辞机制与现代品牌文案应用（如苏轼《定风波》《赤壁赋》、李白《将进酒》、庄子《逍遥游》、陶渊明《饮酒》、辛弃疾《青玉案》、王羲之《兰亭集序》、范仲淹《岳阳楼记》、张岱《湖心亭看雪》）。keyword 检索标题、金句、全文或文案应用，author 限定作者（如「苏轼」「李白」「庄子」「陶渊明」「辛弃疾」「王羲之」），dynasty 限定朝代（如「唐代」「宋代」「先秦」「魏晋」「明清」），theme 限定情感原型（如「豁达超脱」「宇宙意识」「极致自信」「极简孤雅」「家国大任」）。返回 JSON 字符串，含全文、修辞分析与文案应用密码。
    """
    try:
        import sqlite3
        db_path = KB_DB_PATH
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query_sql = "SELECT * FROM classical_chinese_masterpieces WHERE 1=1"
        params = []
        if author:
            query_sql += " AND author LIKE ?"
            params.append(f"%{author}%")
        if dynasty:
            query_sql += " AND dynasty LIKE ?"
            params.append(f"%{dynasty}%")
        if theme:
            query_sql += " AND emotional_archetype LIKE ?"
            params.append(f"%{theme}%")
        if keyword:
            query_sql += " AND (title LIKE ? OR golden_lines LIKE ? OR full_text LIKE ? OR copywriting_application LIKE ?)"
            params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])

        query_sql += " ORDER BY id ASC"
        cursor.execute(query_sql, params)
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        return json.dumps({"total": len(rows), "masterpieces": rows}, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: query_oscar_wilde_epigrams ──────────────────
@mcp.tool(
    title="王尔德金句检索",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def query_oscar_wilde_epigrams(
    keyword: str = "",
    work: str = "",
    theme: str = ""
) -> str:
    """Query the Oscar Wilde paradox epigram and works library, with bilingual texts, paradox mechanisms and modern brand copywriting applications (e.g. '爱自己是终身浪漫的开始', '我们都在阴沟里但仍有人仰望星空', '我能抗拒一切除了诱惑', '做你自己因为别人已经有人做了', '摆脱诱惑的唯一方法是向它屈服'). 'keyword' searches the English quote, Chinese translation, paradox mechanism or copywriting application, 'work' filters the source work (e.g. '道连·格雷的画像', '温夫人的扇子', '不可儿戏', '理想丈夫', '自深深处') and 'theme' the theme (e.g. '悦己与浪漫', '欲望与诱惑', '独立与个性', '艺术与现实', '真实与假面'). Returns a JSON string with bilingual texts, paradox breakdowns and copywriting insights.

    中文：检索奥斯卡·王尔德唯美主义与悖论金句库，含双语文本、悖论机制与现代品牌文案应用（如「爱自己是终身浪漫的开始」「我们都在阴沟里但仍有人仰望星空」「我能抗拒一切除了诱惑」「做你自己因为别人已经有人做了」「摆脱诱惑的唯一方法是向它屈服」）。keyword 检索英文金句、中文译文、悖论机制或文案应用，work 限定出处作品（如「道连·格雷的画像」「温夫人的扇子」「不可儿戏」「理想丈夫」「自深深处」），theme 限定主题（如「悦己与浪漫」「欲望与诱惑」「独立与个性」「艺术与现实」「真实与假面」）。返回 JSON 字符串，含双语文本、悖论拆解与文案洞察。
    """
    try:
        import sqlite3
        db_path = KB_DB_PATH
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query_sql = "SELECT * FROM oscar_wilde_corpus WHERE 1=1"
        params = []
        if work:
            query_sql += " AND work LIKE ?"
            params.append(f"%{work}%")
        if theme:
            query_sql += " AND theme LIKE ?"
            params.append(f"%{theme}%")
        if keyword:
            query_sql += " AND (chinese_translation LIKE ? OR english_quote LIKE ? OR paradox_mechanism LIKE ? OR copywriting_application LIKE ?)"
            params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])

        query_sql += " ORDER BY id ASC"
        cursor.execute(query_sql, params)
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        return json.dumps({"total": len(rows), "epigrams": rows}, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: query_classical_chinese_fulltext ────────────
@mcp.tool(
    title="古典文学全文检索",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def query_classical_chinese_fulltext(
    keyword: str = "",
    genre: str = "",
    dynasty: str = "",
    author: str = "",
    limit: int = 20
) -> str:
    """Query full unabridged texts of Classical Chinese literature across all major genres (诗经、楚辞、赋、唐诗、宋词、元曲、历代名散文), together with historical backgrounds and aesthetic rhythmic features. 'keyword' searches title, author, full text or annotations; 'genre' filters the genre ('诗经', '楚辞', '赋', '唐诗', '宋词', '元曲', '散文'); 'dynasty' the dynasty ('先秦', '汉代', '三国·魏', '晋代', '唐代', '宋代', '元代', '明代', '清代'); 'author' the author name (e.g. '屈原', '李白', '杜甫', '苏轼', '辛弃疾', '李清照', '关汉卿', '王羲之', '陶渊明', '范仲淹', '张岱'); and 'limit' caps the number of results (default 20). Returns a JSON string with the full texts and background analyses.

    中文：检索中国古典文学各主要体裁（诗经、楚辞、赋、唐诗、宋词、元曲、历代名散文）的完整全文，附历史背景与审美声律特征。keyword 检索标题、作者、全文或注解；genre 限定体裁（「诗经」「楚辞」「赋」「唐诗」「宋词」「元曲」「散文」）；dynasty 限定朝代（「先秦」「汉代」「三国·魏」「晋代」「唐代」「宋代」「元代」「明代」「清代」）；author 限定作者（如「屈原」「李白」「杜甫」「苏轼」「辛弃疾」「李清照」「关汉卿」「王羲之」「陶渊明」「范仲淹」「张岱」）；limit 控制返回条数（默认 20）。返回 JSON 字符串，含全文与背景分析。
    """
    try:
        import sqlite3
        db_path = KB_DB_PATH
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query_sql = "SELECT * FROM classical_chinese_fulltext WHERE 1=1"
        params = []
        if genre:
            query_sql += " AND genre LIKE ?"
            params.append(f"%{genre}%")
        if dynasty:
            query_sql += " AND dynasty LIKE ?"
            params.append(f"%{dynasty}%")
        if author:
            query_sql += " AND author LIKE ?"
            params.append(f"%{author}%")
        if keyword:
            query_sql += " AND (title LIKE ? OR full_text LIKE ? OR background_and_annotation LIKE ? OR aesthetic_features LIKE ?)"
            params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])

        query_sql += " ORDER BY id ASC LIMIT ?"
        params.append(limit)

        cursor.execute(query_sql, params)
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        return json.dumps({"total": len(rows), "fulltexts": rows}, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: query_classical_chinese_golden_quotes ───────
@mcp.tool(
    title="古典金句检索",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def query_classical_chinese_golden_quotes(
    keyword: str = "",
    emotional_archetype: str = "",
    genre: str = "",
    dynasty: str = "",
    limit: int = 30
) -> str:
    """Query extracted golden quotes from Classical Chinese literature with rhetorical mechanisms and modern brand copywriting directives, linked to the original full texts and with deep breakdowns of 赋比兴, 虚实, 互文, 白描, 气象 and 通感. 'keyword' searches quote text, work title, rhetoric mechanism or copywriting application; 'emotional_archetype' filters the emotional archetype (e.g. '豁达豪迈', '旷达圆满', '知己共情', '纯爱追求', '家国深情', '极简孤雅', '破局逆袭'); 'genre' the genre ('诗经', '楚辞', '赋', '唐诗', '宋词', '元曲', '散文'); 'dynasty' the dynasty ('先秦', '三国·魏', '晋代', '唐代', '宋代', '元代', '明代', '明末清初'); and 'limit' the number of results (default 30). Returns a JSON string with the quotes, rhetoric analyses and copywriting directives.

    中文：检索从古典文学中提炼的金句，附修辞机制与现代品牌文案指要，并与原文全文关联，深度拆解赋比兴、虚实、互文、白描、气象、通感。keyword 检索金句文本、篇名、修辞机制或文案应用；emotional_archetype 限定情感原型（如「豁达豪迈」「旷达圆满」「知己共情」「纯爱追求」「家国深情」「极简孤雅」「破局逆袭」）；genre 限定体裁（「诗经」「楚辞」「赋」「唐诗」「宋词」「元曲」「散文」）；dynasty 限定朝代（「先秦」「三国·魏」「晋代」「唐代」「宋代」「元代」「明代」「明末清初」）；limit 控制返回条数（默认 30）。返回 JSON 字符串，含金句、修辞分析与文案指要。
    """
    try:
        import sqlite3
        db_path = KB_DB_PATH
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query_sql = "SELECT * FROM classical_chinese_golden_quotes WHERE 1=1"
        params = []
        if emotional_archetype:
            query_sql += " AND emotional_archetype LIKE ?"
            params.append(f"%{emotional_archetype}%")
        if genre:
            query_sql += " AND genre LIKE ?"
            params.append(f"%{genre}%")
        if dynasty:
            query_sql += " AND dynasty LIKE ?"
            params.append(f"%{dynasty}%")
        if keyword:
            query_sql += " AND (quote_text LIKE ? OR work_title LIKE ? OR author LIKE ? OR rhetorical_mechanisms LIKE ? OR copywriting_application LIKE ?)"
            params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])

        query_sql += " ORDER BY id ASC LIMIT ?"
        params.append(limit)

        cursor.execute(query_sql, params)
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        return json.dumps({"total": len(rows), "golden_quotes": rows}, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: query_master_writers_originals ──────────────
@mcp.tool(
    title="名家外文原作检索",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def query_master_writers_originals(
    writer: str = "",
    work: str = "",
    keyword: str = "",
    language: str = "",
    limit: int = 20
) -> str:
    """Query the master writers originals database (外文原作原本库) holding original foreign texts, chapter excerpts, themes and literary philosophy across global master writers (Oscar Wilde, Shakespeare, Duras, Fitzgerald, Hemingway, Camus, Maugham, Zweig, Borges, Tagore, Kafka). 'writer' accepts English or Chinese (e.g. 'Oscar Wilde', '王尔德', 'Shakespeare', '莎士比亚', 'Duras', '杜拉斯', 'Camus', '加缪'), 'work' accepts English or Chinese (e.g. 'The Picture of Dorian Gray', '道连·格雷的画像', 'Hamlet', '哈姆雷特', 'L'Amant', '情人'), 'keyword' searches the original text or philosophy, 'language' filters the source language ('English', 'French', 'German', 'Spanish', 'Bengali/English') and 'limit' caps the results (default 20). Returns a JSON string with the original texts, context and philosophical themes.

    中文：检索名家外文原作原本库，含全球文学大师（王尔德、莎士比亚、杜拉斯、菲茨杰拉德、海明威、加缪、毛姆、茨威格、博尔赫斯、泰戈尔、卡夫卡）的原文、章节节选、主题与文学哲思。writer 支持中英文（如 'Oscar Wilde'、'王尔德'、'Shakespeare'、'莎士比亚'、'Duras'、'杜拉斯'、'Camus'、'加缪'），work 支持中英文篇名（如 'The Picture of Dorian Gray'、'道连·格雷的画像'、'Hamlet'、'哈姆雷特'、'L'Amant'、'情人'），keyword 检索原文或哲思，language 限定原文语种（'English'、'French'、'German'、'Spanish'、'Bengali/English'），limit 控制返回条数（默认 20）。返回 JSON 字符串，含原文、上下文与哲思主题。
    """
    try:
        import sqlite3
        db_path = KB_DB_PATH
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query_sql = "SELECT * FROM master_writers_originals WHERE 1=1"
        params = []
        if writer:
            query_sql += " AND (writer_name_en LIKE ? OR writer_name_cn LIKE ?)"
            params.extend([f"%{writer}%", f"%{writer}%"])
        if work:
            query_sql += " AND (work_title_en LIKE ? OR work_title_cn LIKE ?)"
            params.extend([f"%{work}%", f"%{work}%"])
        if language:
            query_sql += " AND source_language LIKE ?"
            params.append(f"%{language}%")
        if keyword:
            query_sql += " AND (original_text_extract LIKE ? OR themes_and_philosophy LIKE ?)"
            params.extend([f"%{keyword}%", f"%{keyword}%"])

        query_sql += " ORDER BY id ASC LIMIT ?"
        params.append(limit)

        cursor.execute(query_sql, params)
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        return json.dumps({"total": len(rows), "originals": rows}, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: query_master_writers_translations ───────────
@mcp.tool(
    title="名家译本检索",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def query_master_writers_translations(
    translator: str = "",
    work: str = "",
    keyword: str = "",
    limit: int = 20
) -> str:
    """Query the master writers translations database (名家翻译译本库) for canonical Chinese translations by legendary masters (朱生豪, 王道乾, 余光中, 巫宁坤, 傅雷, 郑振铎, 周煦良, 舒昌善, 王永年, 叶廷芳, 杜小真, 柳鸣九), with translation-school analyses, stylistic aesthetics and translator commentaries. 'translator' filters the translator (e.g. '王道乾', '朱生豪', '余光中', '巫宁坤', '郑振铎', '周煦良', '舒昌善', '叶廷芳', '杜小真'), 'work' the Chinese work title (e.g. '情人', '哈姆雷特', '温夫人的扇子', '了不起的盖茨比', '飞鸟集', '月亮与六便士', '变形记'), 'keyword' searches the translation text, style analysis or commentary, and 'limit' caps the results (default 20). Returns a JSON string with the translations, style critiques and translator commentaries.

    中文：检索名家翻译译本库，含翻译大师（朱生豪、王道乾、余光中、巫宁坤、傅雷、郑振铎、周煦良、舒昌善、王永年、叶廷芳、杜小真、柳鸣九等）的经典中译，以及译派分析、文体美学与译者评注。translator 限定译者（如「王道乾」「朱生豪」「余光中」「巫宁坤」「郑振铎」「周煦良」「舒昌善」「叶廷芳」「杜小真」），work 限定中文篇名（如「情人」「哈姆雷特」「温夫人的扇子」「了不起的盖茨比」「飞鸟集」「月亮与六便士」「变形记」），keyword 检索译文、风格分析或译者评注，limit 控制返回条数（默认 20）。返回 JSON 字符串，含译本、风格评析与译者评注。
    """
    try:
        import sqlite3
        db_path = KB_DB_PATH
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query_sql = "SELECT * FROM master_writers_translations WHERE 1=1"
        params = []
        if translator:
            query_sql += " AND translator LIKE ?"
            params.append(f"%{translator}%")
        if work:
            query_sql += " AND work_title_cn LIKE ?"
            params.append(f"%{work}%")
        if keyword:
            query_sql += " AND (translation_text LIKE ? OR translation_school_and_style LIKE ? OR translator_commentary LIKE ?)"
            params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])

        query_sql += " ORDER BY id ASC LIMIT ?"
        params.append(limit)

        cursor.execute(query_sql, params)
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        return json.dumps({"total": len(rows), "translations": rows}, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: query_master_writers_golden_quotes ──────────
@mcp.tool(
    title="大师金句检索",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def query_master_writers_golden_quotes(
    writer: str = "",
    theme: str = "",
    keyword: str = "",
    limit: int = 30
) -> str:
    """Query the master writers golden epigram and paradox matrix (大师金句库) with canonical bilingual quotes, paradox mechanisms, cognitive subversion models, theme tags and modern advertising and brand copywriting blueprints (featuring Oscar Wilde paradoxes, Shakespeare, Duras, Fitzgerald, Hemingway, Camus, Maugham, Zweig, Borges, Tagore, Kafka). 'writer' accepts Chinese or English (e.g. '王尔德', 'Oscar Wilde', '莎士比亚', '杜拉斯', '海明威', '加缪', '毛姆', '泰戈尔'), 'theme' filters the theme tag (e.g. '悦己与浪漫', '欲望与诱惑', '独立与个性', '理想主义', '硬汉精神', '反容貌焦虑', '流动的盛宴'), 'keyword' searches the English quote, Chinese translation, paradox mechanism or copywriting application, and 'limit' caps the results (default 30). Returns a JSON string with bilingual texts, rhetorical breakdowns and actionable copywriting directives.

    中文：检索大师金句库，含经典双语金句、悖论机制、认知颠覆模型、主题标签与现代广告与品牌文案蓝图（覆盖王尔德悖论、莎士比亚、杜拉斯、菲茨杰拉德、海明威、加缪、毛姆、茨威格、博尔赫斯、泰戈尔、卡夫卡）。writer 支持中英文（如「王尔德」「Oscar Wilde」「莎士比亚」「杜拉斯」「海明威」「加缪」「毛姆」「泰戈尔」），theme 限定主题标签（如「悦己与浪漫」「欲望与诱惑」「独立与个性」「理想主义」「硬汉精神」「反容貌焦虑」「流动的盛宴」），keyword 检索英文金句、中文译文、悖论机制或文案应用，limit 控制返回条数（默认 30）。返回 JSON 字符串，含双语文本、修辞拆解与可落地的文案指要。
    """
    try:
        import sqlite3
        db_path = KB_DB_PATH
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query_sql = "SELECT * FROM master_writers_golden_quotes WHERE 1=1"
        params = []
        if writer:
            query_sql += " AND (writer_name_cn LIKE ? OR writer_name_en LIKE ?)"
            params.extend([f"%{writer}%", f"%{writer}%"])
        if theme:
            query_sql += " AND theme_tags_json LIKE ?"
            params.append(f"%{theme}%")
        if keyword:
            query_sql += " AND (translated_quote_cn LIKE ? OR original_quote_lang LIKE ? OR source_work LIKE ? OR rhetorical_and_paradox_mechanism LIKE ? OR copywriting_application LIKE ?)"
            params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])

        query_sql += " ORDER BY id ASC LIMIT ?"
        params.append(limit)

        cursor.execute(query_sql, params)
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        return json.dumps({"total": len(rows), "epigrams": rows}, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: audit_and_optimize_copywriting ──────────────
@mcp.tool(
    title="文案综合审计优化",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def audit_and_optimize_copywriting(
    text: str,
    target_brand: str = "",
    target_genre: str = ""
) -> str:
    """Perform a comprehensive linguistic, rhythmic, rhetorical and advertising audit on any copy or slogan. It evaluates six dimensions: (1) phonetic cadence — Ping-Ze tones, the Ze-Qi-Ping-Shou rule, 13-Zhe rhymes and breath flow; (2) literary genre fingerprint — 诗经/楚辞/赋/唐诗/宋词/元曲/散文/王尔德/杜拉斯/海明威; (3) cognitive tension and paradox subversion — A!=B, day/night contrast and micro-sensory triggers; (4) compliance with 27 classic advertising books — Trout positioning, LF8 desires, Sugarman slide and the 4U laws; (5) text purity and dehydration — detection and penalization of clichés, water fluff and Europeanized glue words; (6) algorithmic elevation — three refined variations. 'text' is the slogan or copy to audit, while 'target_brand' and 'target_genre' (e.g. '宋词', '王尔德', '海明威', '唐诗') are optional context. Returns a JSON string with detailed audit scores, diagnostics and the three masterclass elevation variants (声律工整格, 思想悖论格, 古典物象格).

    中文：对任意文案或口号做语言学、声律、修辞与广告学综合审计，评估六个维度：（1）声律节奏——平仄、仄起平收、十三辙押韵与气口流转；（2）文学体裁指纹——诗经/楚辞/赋/唐诗/宋词/元曲/散文/王尔德/杜拉斯/海明威；（3）认知张力与悖论颠覆——A!=B、昼夜对照、微感官触发；（4）27 部经典广告学合规性——特劳特定位、LF8 欲望、休格曼滑梯、4U 法则；（5）文本纯度与脱水——套话、注水词、欧化胶水词的识别与扣分；（6）算法化升华。text 为待审文案或口号，target_brand 与 target_genre（如「宋词」「王尔德」「海明威」「唐诗」）为可选语境。返回 JSON 字符串，含详细审计评分、诊断明细与 3 个大师级升华变体（声律工整格、思想悖论格、古典物象格）。
    """
    try:
        from agents.copywriting_art_auditor import CopywritingMasteryAuditor
        auditor = CopywritingMasteryAuditor()
        audit_result = auditor.audit_copywriting(text, brand=target_brand, target_genre=target_genre)
        report_md = auditor.render_markdown_report(audit_result)
        audit_result["markdown_report"] = report_md
        return json.dumps(audit_result, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: audit_psycholinguistic_activation ───────────
@mcp.tool(
    title="心理语言激活审计",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def audit_psycholinguistic_activation(
    text: str,
    target_focus: str = ""
) -> str:
    """Audit the neurological, psycholinguistic and behavioral activation power of any copywriting or slogan, grounded in 10 landmark neuroscience and psychology papers: embodied neural simulation (Pulvermüller 2005, González 2006), somatic markers and vmPFC intuitive decision-making (Damasio 1994), the Berger SPEACC language activation matrix (Jonah Berger 2023, Bryan 2011), the linguistic category model and verb embodiment hierarchy (Semin & Fiedler 1988, Packard & Berger 2021), processing fluency and rhyme-as-reason (Alter & Oppenheimer 2009, McGlone 2000), regulatory focus theory (Higgins 1997), VAD high-arousal physiological drive (Warriner & Brysbaert 2013) and sound symbolism (Ramachandran & Hubbard 2001). 'text' is the slogan or copywriting to analyze and 'target_focus' optionally sets the motivational orientation ('promotion' or 'prevention'). Returns a JSON string with embodied simulation scores, somatic marker relief ratios, Berger SPEACC metrics, the LCM verb hierarchy, regulatory fit and neuro-elevations.

    中文：评估任意文案或口号的神经、心理语言与行为激活力，依据 10 篇神经科学与心理学里程碑文献：具身神经拟真（Pulvermüller 2005、González 2006）、躯体标记与腹内侧前额叶直觉决策（Damasio 1994）、乔纳·伯杰 SPEACC 语言激活矩阵（Jonah Berger 2023、Bryan 2011）、语言范畴模型与动词具身层级（Semin & Fiedler 1988、Packard & Berger 2021）、加工流畅度与押韵即真理（Alter & Oppenheimer 2009、McGlone 2000）、调节聚焦理论（Higgins 1997）、VAD 情绪三维高唤醒生理驱动（Warriner & Brysbaert 2013）、语音象征与跨模态感官通感（Ramachandran & Hubbard 2001）。text 为待分析文案或口号，target_focus 可选设定动机取向（'promotion' 或 'prevention'）。返回 JSON 字符串，含具身模拟评分、躯体标记释压比、Berger SPEACC 指标、语言范畴模型动词层级、调节匹配与神经升华建议。
    """
    try:
        from agents.psycholinguistic_activator import PsycholinguisticActivator
        activator = PsycholinguisticActivator()
        result = activator.audit_full_psycholinguistics(text, target_focus=target_focus)
        result["markdown_section"] = activator.render_markdown_section(result)
        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: query_psycholinguistic_canon ────────────────
@mcp.tool(
    title="心理语言文库检索",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def query_psycholinguistic_canon(
    school_name: str = "",
    figure_or_author: str = "",
    keyword: str = "",
    limit: int = 5
) -> str:
    """Query the psycholinguistic and neurological activation canon knowledge base, which contains 10 seminal psychology schools, landmark research papers, neural mechanisms, algorithmic formulas and copywriting applications. 'school_name' optionally filters the school (e.g. '具身认知', '躯体标记', 'SPEACC', '语言范畴模型', '调节聚焦'), 'figure_or_author' the researcher (e.g. 'Damasio', 'Jonah Berger', 'Pulvermüller', 'Higgins', 'Langer'), 'keyword' searches mechanisms, papers or application insights, and 'limit' caps the results (default 5). Returns a JSON string with the matched psycholinguistic canon entries.

    中文：检索心理语言与神经激活经典文库，内含 10 个心理学派、里程碑研究论文、神经机制、算法公式与文案应用。school_name 可限定流派（如「具身认知」「躯体标记」「SPEACC」「语言范畴模型」「调节聚焦」），figure_or_author 可限定研究者（如「Damasio」「Jonah Berger」「Pulvermüller」「Higgins」「Langer」），keyword 检索机制、论文或应用洞察，limit 控制返回条数（默认 5）。返回 JSON 字符串，含匹配的文库条目。
    """
    try:
        conn = sqlite3.connect(str(KB_DB_PATH))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query_sql = "SELECT * FROM psycholinguistic_activation_canon WHERE 1=1"
        params = []

        if school_name:
            query_sql += " AND (school_name_cn LIKE ? OR school_name_en LIKE ?)"
            params.extend([f"%{school_name}%", f"%{school_name}%"])
        if figure_or_author:
            query_sql += " AND key_figures LIKE ?"
            params.append(f"%{figure_or_author}%")
        if keyword:
            query_sql += " AND (core_psychological_mechanism LIKE ? OR seminal_papers_and_books LIKE ? OR copywriting_application_insight LIKE ? OR canonical_benchmark_cases LIKE ?)"
            params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])

        query_sql += " ORDER BY id ASC LIMIT ?"
        params.append(limit)

        cursor.execute(query_sql, params)
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        return json.dumps({"total": len(rows), "schools": rows}, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: call_feishu_bot ─────────────────────────────
@mcp.tool(
    title="飞书机器人本地调用",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def call_feishu_bot(
    message: str,
    user_id: str = "",
    chat_id: str = ""
) -> str:
    """Invoke the Feishu bot unified adapter locally with any user command or creative query; it classifies the intent and dispatches automatically. Triggers: copy polishing and de-fluffing when the message asks for '诊断', '润色', '去爹味' or '改写'; exemplar reverse-engineering when it asks for '示例文案', '为什么好', '拆解' or '超越示例'; mastery copywriting and neuro audit when it explicitly asks for '审计', '打分', '评分' or '平仄检查'; creative puns and double entendre when it asks for '双关' or '谐音梗'; and the full creative strategy matrix with slogans by default for slogan or campaign requests. 'message' is the user input (e.g. '帮霸王茶姬写5个新中式口号', '审计文案：自律给我自由'), while 'user_id' and 'chat_id' are optional identifiers. Returns a JSON string with the action type, native Feishu card markdown and native Feishu interactive card payload; nothing is sent to Feishu.

    中文：在本地调用飞书机器人统一适配器处理任意用户指令或创意请求，自动识别意图并分派。触发规则：消息含「诊断」「润色」「去爹味」「改写」时走文案润色去爹味；含「示例文案」「为什么好」「拆解」「超越示例」时走标杆文案逆向拆解；含「审计」「打分」「评分」「平仄检查」时走大师级文案与神经审计；含「双关」「谐音梗」时走双关谐音梗生成；其余口号或传播诉求默认走完整创意策略矩阵并产出多个口号方案。message 为用户输入（如「帮霸王茶姬写5个新中式口号」「审计文案：自律给我自由」），user_id 与 chat_id 可选。返回 JSON 字符串，含动作类型、飞书卡片 markdown 与交互卡片 JSON；不会真的向飞书发送消息。
    """
    try:
        from integrations.feishu_bot_adapter import FeishuBotAdapter
        adapter = FeishuBotAdapter()
        res = adapter.handle_feishu_message(message, user_id=user_id, chat_id=chat_id)
        return json.dumps(res, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool: push_feishu_webhook ─────────────────────────
@mcp.tool(
    title="飞书Webhook推送",
    annotations=ToolAnnotations(
        readOnlyHint=False,
        destructiveHint=False,
        idempotentHint=False,
        openWorldHint=True,
    ),
)
def push_feishu_webhook(
    webhook_url: str,
    message: str
) -> str:
    """Generate a Feishu creative card from a user message and push it to a Feishu group webhook URL, which sends a real HTTP request to open.feishu.cn. 'webhook_url' is the custom robot webhook and 'message' is the creative request to process. Returns a JSON string with the action type, push delivery status and a card markdown preview.

    中文：根据用户消息生成飞书创意卡片，并推送至飞书群自定义机器人 webhook（会向 open.feishu.cn 发起真实 HTTP 请求）。webhook_url 为自定义机器人地址，message 为待处理的创意请求。返回 JSON 字符串，含动作类型、推送状态与卡片 markdown 预览。
    """
    try:
        from integrations.feishu_bot_adapter import FeishuBotAdapter
        adapter = FeishuBotAdapter()
        res = adapter.handle_feishu_message(message)
        push_status = adapter.send_to_webhook(webhook_url, res["interactive_card"])
        return json.dumps({
            "action": res["action"],
            "push_status": push_status,
            "card_markdown_preview": res["card_markdown"][:300]
        }, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Entry point ───────────────────────────────────────


def _enforce_additional_properties_false(server: MCPServer) -> None:
    """Add "additionalProperties": false to every registered tool's inputSchema."""
    manager = getattr(server, "_tool_manager", None)
    tools = getattr(manager, "_tools", None)
    if not isinstance(tools, dict):
        return
    for tool in tools.values():
        params = getattr(tool, "parameters", None)
        if isinstance(params, dict):
            params["additionalProperties"] = False


_enforce_additional_properties_false(mcp)


def main() -> None:
    """Run the via54ADIdeahub MCP server over stdio (console_scripts entry point)."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()









