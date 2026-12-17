import json
import os
import tempfile
import unittest

from helpers import WebClient, app, make_user
import app as app_module
import database

MODEL = {"dataset": "test", "rows": 1, "score": 0.5, "rules": [
    {"name": "IA-TEST", "level": "moyen", "message": "m",
     "conditions": [{"field": "age", "op": ">", "value": "12"}]}]}


class AiTests(unittest.TestCase):
    def test_import_creates_inactive_rule_once(self):
        path = os.path.join(tempfile.mkdtemp(), "ai_model.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(MODEL, f)
        app_module.AI_MODEL = path
        make_user("ai1", "ai_expert")
        c = WebClient(); c.login("ai1", "secret1")
        self.assertEqual(c.get("/admin/ai").status_code, 200)
        c.post("/admin/ai/import"); c.post("/admin/ai/import")
        with app.app_context():
            rows = database.get_db().execute("SELECT active FROM rules WHERE name = 'IA-TEST'").fetchall()
        self.assertEqual([r["active"] for r in rows], [0])

    def test_user_has_no_access(self):
        make_user("ai2", "user")
        c = WebClient(); c.login("ai2", "secret1")
        self.assertEqual(c.get("/admin/ai").status_code, 403)
