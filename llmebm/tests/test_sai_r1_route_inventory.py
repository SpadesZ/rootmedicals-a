# 模組定位: SAI 稽核 r1（M-4）llmebm 全部路由的授權清單測試。
# 主要責任: 列舉 main_ebm.py 每一條 @app.<method>(path) 路由，每一條都必須落在三類之一，而且只能一類：
#   1. KEY：dependencies=API_KEY_REQUIRED（具名 client key／session cookie，M4-6、M5-6）。
#   2. TOKEN：函式一開始就呼叫 _require_review_token／_require_hierarchy_admin_token，或 generation 的雙重檢查
#      （醫學審核、階層管理、主題產生用的 token，沒有就 403）。
#   3. PUBLIC：明列在 PUBLIC_READ_ROUTES、並寫明理由的唯讀路由（閱讀頁、主題內容、科別樹等，不含病人資料）。
#   會寫入的方法（POST／PUT／PATCH／DELETE）不能是 PUBLIC。新增路由卻沒有分類，或白名單裡有不存在的路由，都會失敗。
# 輸入契約: main_ebm.py 需要 jinja2 才能 import（CI 的最小依賴沒有），所以這裡用 AST 讀路由與守門呼叫；
#   守門函式本身的行為（錯 token → 403、缺金鑰 → 401／503）由 test_endpoint_auth.py 與 topic_security 測試負責。
# 維護提醒: 新增公開路由時要在 PUBLIC_READ_ROUTES 寫理由；新增寫入路由一定要 KEY 或 TOKEN。
# ----------------------------------------------------------------------------------------------------

import ast
import pathlib
import unittest

LLMEBM_ROOT = pathlib.Path(__file__).resolve().parents[1]
MAIN = LLMEBM_ROOT / "main_ebm.py"

HTTP_METHODS = {"get", "post", "put", "patch", "delete"}
WRITE_METHODS = {"post", "put", "patch", "delete"}
TOKEN_GUARDS = {"_require_review_token", "_require_hierarchy_admin_token"}

# (method, path) -> 為什麼可以不登入。
PUBLIC_READ_ROUTES = {
    ("get", "/favicon.ico"): "static icon",
    ("get", "/"): "home page shell; data comes from other routes",
    ("get", "/admin"): "admin page shell; every admin action needs a token",
    ("get", "/topic/{topic_name}"): "topic reading page shell",
    ("get", "/api/v1/topic/{topic_name}/sidebar"): "published topic outline",
    ("get", "/api/v1/topic/{topic_name}/manifest"): "published topic structure",
    ("get", "/api/v1/topic/{topic_name}/content/status"): "which slots have published content",
    ("get", "/api/v1/topic/{topic_name}/content/{slot_id}"): "published, medically reviewed content",
    ("get", "/api/v1/topic/{topic_name}/user-state"): "reader UI state; writing it needs a key",
    ("get", "/api/health"): "liveness only (ok/status)",
    ("get", "/api/v1/settings"): "brand name and logo; writing needs the hierarchy token",
    ("get", "/api/v1/specialties"): "specialty list",
    ("get", "/api/v1/specialties/{specialty_name}/tree"): "specialty -> topic tree",
    ("get", "/api/v1/analyze-soap"): "410 tombstone; processes nothing",
    ("get", "/api/v1/admin/taxonomy"): "taxonomy node names (no clinical data); writing needs the hierarchy token",
    ("get", "/api/v1/topic/{topic_name}/sidebar/flat"): "published topic outline (flat)",
}


def _call_names(node: ast.AST) -> set[str]:
    names = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            if isinstance(child.func, ast.Name):
                names.add(child.func.id)
            elif isinstance(child.func, ast.Attribute):
                names.add(child.func.attr)
    return names


def _first_statements(func: ast.AST, limit: int = 3):
    """Top-level statements before any real work (docstring skipped); a guard inside a leading try counts."""
    body = [stmt for stmt in func.body
            if not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str))]
    first = body[:limit]
    if first and isinstance(first[0], ast.Try):
        first = first[0].body[:limit] + first[1:]
    return first


def route_table(source: str):
    tree = ast.parse(source)
    routes = {}
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for deco in node.decorator_list:
            if not (isinstance(deco, ast.Call) and isinstance(deco.func, ast.Attribute)
                    and isinstance(deco.func.value, ast.Name) and deco.func.value.id == "app"
                    and deco.func.attr in HTTP_METHODS and deco.args and isinstance(deco.args[0], ast.Constant)):
                continue
            deps = next((ast.get_source_segment(source, kw.value) for kw in deco.keywords if kw.arg == "dependencies"), None)
            routes[(deco.func.attr, deco.args[0].value)] = (node, deps)
    return routes


def classify(node: ast.AST, deps) -> set[str]:
    kinds = set()
    if deps == "API_KEY_REQUIRED":
        kinds.add("KEY")
    leading = set()
    for stmt in _first_statements(node):
        leading |= _call_names(stmt)
    if leading & TOKEN_GUARDS:
        kinds.add("TOKEN")
    # generate: operator token OR reviewer token, otherwise 403 (both checks are in the leading statements).
    if {"generation_request_authorized", "review_request_authorized"} <= leading:
        kinds.add("TOKEN")
    return kinds


class LlmebmRouteInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = MAIN.read_text(encoding="utf-8")
        cls.routes = route_table(cls.source)

    def test_inventory_found_the_routes(self):
        self.assertGreaterEqual(len(self.routes), 40)

    def test_every_route_is_key_token_or_listed_public(self):
        unclassified = []
        for (method, path), (node, deps) in sorted(self.routes.items()):
            kinds = classify(node, deps)
            public = (method, path) in PUBLIC_READ_ROUTES
            with self.subTest(route=f"{method.upper()} {path}"):
                if public:
                    self.assertEqual(kinds, set(), "a public route must not also be guarded; take it off the allowlist")
                elif not kinds:
                    unclassified.append(f"{method.upper()} {path}")
        self.assertEqual(unclassified, [], "routes with no key, no token and no public-allowlist entry")

    def test_no_write_route_is_public(self):
        for (method, path) in PUBLIC_READ_ROUTES:
            self.assertNotIn(method, WRITE_METHODS, f"{method.upper()} {path}")
        for (method, path), (node, deps) in self.routes.items():
            if method in WRITE_METHODS:
                with self.subTest(route=f"{method.upper()} {path}"):
                    self.assertTrue(classify(node, deps), f"write route {method.upper()} {path} has no key or token")

    def test_allowlist_has_no_stale_entries(self):
        self.assertEqual(set(PUBLIC_READ_ROUTES) - set(self.routes), set())

    def test_token_guards_answer_403(self):
        tree = ast.parse(self.source)
        for name in TOKEN_GUARDS:
            func = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)
            segment = ast.get_source_segment(self.source, func)
            with self.subTest(guard=name):
                self.assertIn("raise HTTPException(status_code=403", segment)

    def test_session_route_and_key_dependency_are_installed(self):
        self.assertIn("install_session_route(app)", self.source)
        self.assertIn("API_KEY_REQUIRED = [Depends(require_llmebm_api_key)]", self.source)


if __name__ == "__main__":
    unittest.main()
