from functools import lru_cache
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = PROJECT_ROOT / "agent_skills"


@lru_cache(maxsize=None)
def load_skill(skill_file: str) -> str:
    return (SKILL_DIR / skill_file).read_text(encoding="utf-8")


def build_agent_prompt(skill_file: str) -> str:
    shared_context = load_skill("shared_context.md")
    agent_skill = load_skill(skill_file)
    return f"{shared_context}\n\n{agent_skill}"

