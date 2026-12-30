def normalize(value):
    # 保留格式化題目需要的空白。
    return value.replace("\r\n", "\n").replace("\r", "\n").removesuffix("\n")


def judge(problem, code, runner, check_output_files=False):
    results = []
    for case in problem["cases"] + problem.get("hidden_cases", []):
        expected_files = case.get("files", {}) if check_output_files else {}
        files = dict(problem["files"])
        files.update({name: value.encode("utf-8") for name, value in case.get("input_files", {}).items()})
        result = runner.run(code, case["input"], files, list(expected_files))
        status = result["status"]
        if status == "OK":
            matches = normalize(result["stdout"]) == normalize(case["output"])
            matches = matches and all(name in result.get("files", {}) and normalize(result["files"][name]) == normalize(value)
                                      for name, value in expected_files.items())
            status = "Accepted" if matches else "Wrong Answer"
        results.append({"status": status})
    return {"status": "Accepted" if all(r["status"] == "Accepted" for r in results) else "Failed",
            "cases": results}
