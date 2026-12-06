#check_images.py 25101198 체 아담 하리스 빈 체 모하마드 슈크리
#run this codes to check whether every image file exists!

import re
from pathlib import Path

text = Path("README.md").read_text(encoding="utf-8")
paths = re.findall(r"!\[[^\]]*\]\((\S+?)\)(?=\s|\||$)", text)

missing = [p for p in paths if not Path(p).exists()]
print(f"{len(paths)} images referenced, {len(missing)} missing")
for p in missing:
    print("MISSING:", p)