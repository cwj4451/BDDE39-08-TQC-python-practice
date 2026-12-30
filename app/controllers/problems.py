from flask import Blueprint, current_app, jsonify, render_template, request

from ..services.judging import judge
from ..services.runner import RunnerUnavailable


def create_problem_blueprint(catalog, runner):
    bp = Blueprint("problems", __name__)

    @bp.get("/")
    def index():
        return render_template("index.html")

    @bp.get("/problems/<problem_id>")
    def solve(problem_id):
        if not catalog.exists(problem_id):
            return "找不到題目", 404
        # 僅回傳頁面框架，題目由瀏覽器向單題 API 取得。
        return render_template("solve.html", problem_id=problem_id)

    @bp.get("/api/problems")
    def list_problems():
        return jsonify(catalog.list())

    @bp.get("/api/problems/<problem_id>")
    def detail(problem_id):
        problem = catalog.get(problem_id)
        if not problem:
            return jsonify(error="找不到題目"), 404
        public = {key: problem[key] for key in (
            "id", "number", "title", "category", "category_name",
            "points", "statement", "starter", "examples")}
        public["sample_input"] = problem["cases"][0]["input"] if problem["cases"] else ""
        return jsonify(public)

    @bp.post("/api/problems/<problem_id>/<action>")
    def execute(problem_id, action):
        if not catalog.exists(problem_id) or action not in ("run", "judge"):
            return jsonify(error="找不到題目或操作"), 404
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or not isinstance(body.get("code"), str):
            return jsonify(error="請提供程式碼"), 400
        code = body["code"]
        stdin = body.get("stdin", "")
        if not isinstance(stdin, str) or len(code.encode("utf-8")) > 65536 or len(stdin.encode("utf-8")) > 32768:
            return jsonify(error="程式碼或輸入資料過大"), 400
        problem = catalog.get(problem_id)
        if action == "judge" and not problem["cases"]:
            return jsonify(error="此題尚未設定測試案例"), 422
        try:
            if action == "run":
                return jsonify(runner.run(code, stdin, problem["files"]))
            return jsonify(judge(problem, code, runner, current_app.config["CHECK_OUTPUT_FILES"]))
        except RunnerUnavailable as exc:
            return jsonify(error=str(exc)), 503

    return bp
