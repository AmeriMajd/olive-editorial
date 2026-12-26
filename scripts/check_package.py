"""Check the expected public skill resources and local Markdown links."""
from pathlib import Path
import re, sys
root = Path(__file__).resolve().parents[1]
skill = root / "skills/design-olive-editorial"
required = ["SKILL.md", "agents/openai.yaml", "LICENSE", "THIRD_PARTY_NOTICES.md", "requirements.txt", "assets/tokens.json", "assets/editorial.css", "assets/starter.html", "scripts/render.py", "scripts/review.py", "scripts/compile_styles.py", "scripts/assets.py", "scripts/integrity.py", "scripts/geometry.js"]
errors = [str(skill / p) for p in required if not (skill / p).is_file()]
for path in [root / "README.md", skill / "SKILL.md", *skill.glob("references/*.md")]:
    if not path.is_file():
        errors.append(str(path)); continue
    for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
        if link.startswith(("http:", "https:", "#", "mailto:")):
            continue
        target = link.split("#", 1)[0]
        if target and not (path.parent / target).exists(): errors.append(f"{path.name}: {target}")
if errors:
    sys.exit("Missing resources:\n" + "\n".join(errors))
print("Public skill resources and local Markdown links are present.")
