"""
考研数学模拟卷生成器 — 本地后端服务。

功能：
  - 静态文件服务（HTML + question-bank图片 + JSON数据）
  - 抽题历史持久化（drawn-history.json，按卷种分开）
  - API: GET/POST 历史记录，POST 重置

用法：
  python server.py [--port 8080]
"""
import json, os, sys, re, urllib.parse
from http.server import HTTPServer, SimpleHTTPRequestHandler
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HISTORY_FILE = os.path.join(BASE_DIR, "drawn-history.json")


def load_history():
    """加载抽题历史"""
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return {"by_exam": {}, "records": []}


def save_history(data):
    """保存抽题历史"""
    with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


class APIHandler(SimpleHTTPRequestHandler):
    """自定义HTTP处理器：静态文件 + API端点"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)

        if parsed.path == '/api/history':
            self._json_response(load_history())
        elif parsed.path.startswith('/api/history/'):
            # /api/history/数一 → 只返回该卷种历史
            exam_type = urllib.parse.unquote(parsed.path.split('/')[-1])
            data = load_history()
            self._json_response({
                "exam_type": exam_type,
                "drawn_ids": data["by_exam"].get(exam_type, {}).get("drawn_ids", []),
                "records": [r for r in data["records"] if r.get("exam_type") == exam_type],
            })
        else:
            super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        content_len = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_len) if content_len > 0 else b'{}'
        try:
            payload = json.loads(body)
        except:
            payload = {}

        if parsed.path == '/api/draw':
            # 记录一次抽题: {exam_type, question_ids}
            self._handle_draw(payload)
        elif parsed.path == '/api/reset':
            # 重置历史: {exam_type, scope: "all"|"subject"|"chapter", subject?, chapter?}
            self._handle_reset(payload)
        else:
            self._json_response({"error": "unknown endpoint"}, 404)

    def _handle_draw(self, payload):
        exam_type = payload.get("exam_type", "")
        question_ids = payload.get("question_ids", [])

        if not exam_type or not question_ids:
            self._json_response({"error": "missing exam_type or question_ids"}, 400)
            return

        data = load_history()

        # 确保 exam_type 存在
        if exam_type not in data["by_exam"]:
            data["by_exam"][exam_type] = {"drawn_ids": []}
        drawn = data["by_exam"][exam_type]["drawn_ids"]

        # 去重追加
        new_ids = [qid for qid in question_ids if qid not in drawn]
        drawn.extend(new_ids)

        # 记录本次生成
        record = {
            "exam_id": datetime.now().strftime("%Y%m%d-%H%M%S"),
            "generated_at": datetime.now().isoformat(),
            "exam_type": exam_type,
            "question_ids": question_ids,
        }
        data["records"].append(record)

        save_history(data)
        self._json_response({
            "ok": True,
            "new_drawn": len(new_ids),
            "total_drawn": len(drawn),
            "exam_type": exam_type,
        })

    def _handle_reset(self, payload):
        exam_type = payload.get("exam_type", "")
        scope = payload.get("scope", "all")  # all | subject | chapter
        subject = payload.get("subject", "")
        chapter = payload.get("chapter")

        data = load_history()

        if exam_type not in data["by_exam"]:
            self._json_response({"ok": True, "removed": 0})
            return

        drawn = data["by_exam"][exam_type]["drawn_ids"]

        if scope == "all":
            removed = len(drawn)
            data["by_exam"][exam_type]["drawn_ids"] = []
        elif scope == "subject":
            # 移除指定科目的所有题 (id格式: "高数-ch1-基础题-选择题-01")
            to_remove = [qid for qid in drawn if qid.startswith(subject + "-")]
            data["by_exam"][exam_type]["drawn_ids"] = [qid for qid in drawn if qid not in to_remove]
            removed = len(to_remove)
        elif scope == "chapter":
            # 移除指定章节 (id中包含 "ch{N}-")
            prefix = f"{subject}-ch{chapter}-"
            to_remove = [qid for qid in drawn if qid.startswith(prefix)]
            data["by_exam"][exam_type]["drawn_ids"] = [qid for qid in drawn if qid not in to_remove]
            removed = len(to_remove)
        else:
            self._json_response({"error": f"unknown scope: {scope}"}, 400)
            return

        # 同时清理records中对应的题
        if scope == "all":
            data["records"] = [r for r in data["records"] if r.get("exam_type") != exam_type]
        # scope=subject/chapter 暂时不动records

        save_history(data)
        self._json_response({
            "ok": True,
            "removed": removed,
            "remaining": len(data["by_exam"][exam_type]["drawn_ids"]),
        })

    def _json_response(self, data, code=200):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', len(body))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def log_message(self, format, *args):
        # 精简日志
        if '/api/' in str(args[0]):
            print(f"[API] {args[0]}")
        else:
            pass  # 不记录静态文件请求


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080

    # 确保 history 文件存在
    if not os.path.exists(HISTORY_FILE):
        save_history({"by_exam": {}, "records": []})

    server = HTTPServer(('0.0.0.0', port), APIHandler)
    print(f"服务器启动: http://localhost:{port}")
    print(f"API 端点: /api/history | /api/draw | /api/reset")
    print(f"按 Ctrl+C 停止")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务器已停止")


if __name__ == '__main__':
    main()
