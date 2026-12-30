"""via54ADIdeahub 随包分发的只读知识库数据 + 路径解析。

数据来源：仓库中的 ``docs/AD_CASES_KB`` 与 ``via54_kb_okf_bundle`` 通过
setuptools 的 ``package-dir`` 映射直接成为本包的子包（``ad_cases_kb`` /
``kb_okf_bundle``），构建时读取原目录，不复制、不移动仓库文件。

路径三级回退（见 :func:`resolve_data_dirs`）：
    ① 环境变量 ``VIA54_ADIDEAHUB_DATA`` 指向的数据根目录；
    ② 本包内随包分发的数据目录（pip install 场景）；
    ③ 仓库根目录（源码直接运行场景）。

可写数据（向量库、本地 KB 数据库）一律落在用户数据目录或环境变量目录，
绝不写入 site-packages。
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

APP_DIR_NAME = "via54ADIdeahub"
DATA_ENV_VAR = "VIA54_ADIDEAHUB_DATA"

DATA_ROOT = Path(__file__).resolve().parent
AD_CASES_KB = DATA_ROOT / "ad_cases_kb"
OKF_BUNDLE = DATA_ROOT / "kb_okf_bundle"


def bundled_data_available() -> bool:
    """本包内是否真的带上了随包分发数据（源码目录下没有子包内容，返回 False）。"""
    try:
        return OKF_BUNDLE.is_dir() and any(OKF_BUNDLE.iterdir())
    except OSError:
        return False


def user_data_root() -> Path:
    """可写数据根目录：环境变量优先，否则平台标准用户数据目录。"""
    env = os.environ.get(DATA_ENV_VAR)
    if env and env.strip():
        return Path(env).expanduser()
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")
    else:
        base = os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")
    return Path(base) / APP_DIR_NAME


def source_root() -> Path:
    """仓库根目录（源码检出场景）：``via54adieahub_data`` 的上级目录。"""
    return DATA_ROOT.parent


# ── 只读数据（三级回退后的数据根） ──────────────────────
def data_root() -> Path:
    """只读知识库数据根：env → 包内 → 仓库根。"""
    return Path(resolve_data_dirs()["root"])


def knowledge_dir() -> Path:
    """``<数据根>/knowledge``（只读；含 brand_profiles、compliance_rules.json 等）。"""
    return data_root() / "knowledge"


def knowledge_file(name: str) -> Path:
    """``<数据根>/knowledge/<name>``；缺失时回退到仓库根，保证源码态可用。"""
    p = knowledge_dir() / name
    if p.exists():
        return p
    fallback = source_root() / "knowledge" / name
    return fallback if fallback.exists() else p


def audience_language_dir() -> Path:
    """``<数据根>/audience_language``（只读语料）。"""
    return data_root() / "audience_language"


# ── 可写数据（用户数据目录 / 环境变量目录） ──────────────
def writable_root() -> Path:
    """可写数据根，与 :func:`user_data_root` 同义。"""
    return user_data_root()


def kb_db_path() -> Path:
    """本地知识库 SQLite（``via54_kb.db``）的可写落点。"""
    return user_data_root() / "via54_kb.db"


def vector_db_path() -> Path:
    """RAG 向量库（``vector.db``）的可写落点。"""
    return user_data_root() / "vector.db"


def brand_profiles_dir(seed: bool = True) -> Path:
    """品牌画像目录（**可写**）：落在用户数据目录。

    首次调用时若目标目录还没有任何 profile，则把随包/仓库内的默认画像
    播种进去，使 pip 安装后开箱即用；之后用户新增或修改的画像不会被覆盖。
    """
    target = user_data_root() / "knowledge" / "brand_profiles"
    target.mkdir(parents=True, exist_ok=True)
    if seed and not any(target.glob("*.json")):
        src = knowledge_dir() / "brand_profiles"
        if not src.is_dir():  # 环境变量目录只给了部分数据时，回退到仓库根
            src = source_root() / "knowledge" / "brand_profiles"
        if src.is_dir():
            for f in sorted(src.glob("*.json")):
                try:
                    shutil.copy2(f, target / f.name)
                except OSError:
                    pass
    return target


def _env_layout(base: Path) -> tuple[Path, Path]:
    """按环境变量目录解析两个数据目录，兼容「数据根」与「仓库根」两种布局。"""
    ad = base / "AD_CASES_KB"
    if not ad.is_dir():
        ad = base / "docs" / "AD_CASES_KB"
    bundle = base / "via54_kb_okf_bundle"
    if not bundle.is_dir():
        bundle = base / "kb_okf_bundle"
    return ad, bundle


def resolve_data_dirs() -> dict:
    """按三级回退返回只读数据目录与可写目录。

    Returns:
        dict: ``source``（env/package/source）、``root``、``ad_cases_kb``、
        ``okf_bundle``、``writable``。
    """
    env = os.environ.get(DATA_ENV_VAR)
    if env and env.strip():
        base = Path(env).expanduser()
        ad, bundle = _env_layout(base)
        return {
            "source": "env",
            "root": base,
            "ad_cases_kb": ad,
            "okf_bundle": bundle,
            "writable": base,
        }
    if bundled_data_available():
        return {
            "source": "package",
            "root": DATA_ROOT,
            "ad_cases_kb": AD_CASES_KB,
            "okf_bundle": OKF_BUNDLE,
            "writable": user_data_root(),
        }
    src = source_root()
    return {
        "source": "source",
        "root": src,
        "ad_cases_kb": src / "docs" / "AD_CASES_KB",
        "okf_bundle": src / "via54_kb_okf_bundle",
        "writable": user_data_root(),
    }
