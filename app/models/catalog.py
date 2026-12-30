import ast
import json
from functools import lru_cache
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
CATEGORIES = {
    1: "基本程式設計", 2: "選擇敘述", 3: "迴圈敘述",
    4: "進階控制流程", 5: "函式", 6: "串列",
    7: "數組、集合與詞典", 8: "字串", 9: "檔案與異常處理",
}
MARKER = re.compile(r"^範例(輸入|輸出)\s*(\d*)\s*$")


def parse_cases(doc):
    cases = []
    current = None
    lines = []
    pending = None

    def finish():
        nonlocal pending
        if current == "輸入":
            pending = "\n".join(lines).strip("\n")
            if pending == "無":
                pending = ""
        elif current == "輸出" and pending is not None:
            cases.append({"input": pending + "\n" if pending else "",
                          "output": "\n".join(lines).strip("\n")})
            pending = None

    for line in doc.splitlines():
        marker = MARKER.fullmatch(line.strip())
        if marker:
            finish()
            current = marker.group(1)
            lines = []
        elif current:
            lines.append(line)
    finish()
    return cases


def display_title(line):
    return re.sub(r"^TQC\+\s*程式語言Python\s*\d+\s*", "", line.strip())


class Catalog:
    """索引只保留題目位置與摘要，題目內容於查詢時載入。"""

    def __init__(self, root=ROOT / "data"):
        self.index = {}
        self.paths = {}
        for category, name in CATEGORIES.items():
            for folder in sorted((Path(root) / str(category)).glob(f"{category}-*")):
                if not re.fullmatch(rf"{category}-(0[1-9]|10)", folder.name):
                    continue
                number = f"{category}{int(folder.name[-2:]):02d}"
                source = folder / f"{number}.py"
                starter = folder / f"PYD{number}.py"
                if not source.is_file() or not starter.is_file():
                    continue
                with source.open(encoding="utf-8-sig") as stream:
                    title = next((display_title(line) for _, line in zip(range(8), stream)
                                  if line.strip().startswith("TQC+")), number)
                self.index[folder.name] = {
                    "id": folder.name, "number": number, "title": title,
                    "category": category, "category_name": name,
                    "points": 20 if category == 4 else 10,
                }
                self.paths[folder.name] = (source, starter)

    def exists(self, problem_id):
        return problem_id in self.index

    def list(self):
        return list(self.index.values())

    @lru_cache(maxsize=16)
    def get(self, problem_id):
        if problem_id not in self.index:
            return None
        source, starter = self.paths[problem_id]
        number = self.index[problem_id]["number"]
        doc = ast.get_docstring(ast.parse(source.read_text(encoding="utf-8-sig"))) or ""
        parts = re.split(r"(?m)^(?=範例(?:輸入|輸出)|輸入與輸出會交雜)", doc, maxsplit=1)
        statement = parts[0].strip()
        examples = parts[1].strip() if len(parts) > 1 else ""
        files = {p.name: p.read_bytes() for p in source.parent.iterdir()
                 if p.is_file() and p.suffix.lower() in (".txt", ".dat")}
        test_path = source.parent / "tests.json"
        tests = json.loads(test_path.read_text(encoding="utf-8")) if test_path.exists() else {}
        cases = tests.get("cases", parse_cases(doc))
        return {
            **self.index[problem_id], "statement": statement,
            "starter": starter.read_text(encoding="utf-8-sig"), "examples": examples,
            "cases": cases, "hidden_cases": tests.get("hidden_cases", []), "files": files,
        }
