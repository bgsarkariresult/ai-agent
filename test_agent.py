import json, os, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
import requests
import agent


class Resp:
    def __init__(self, data=None, ok=True, text=""):
        self.data, self.ok, self.text = data, ok, text
    def json(self):
        return self.data
    def raise_for_status(self):
        if not self.ok:
            raise requests.HTTPError("429")


def run(name, result):
    return {"name": name, "conclusion": result, "html_url": "u", "jobs_url": "j"}


class T(unittest.TestCase):
    def test_broken_only_if_latest_failed(self):
        data = {"workflow_runs": [run("a", "success"), run("a", "failure"), run("b", "failure")]}
        with mock.patch.object(agent, "gh", side_effect=[data, {"jobs": [{"steps": [{"name": "upload", "conclusion": "failure"}]}]}]):
            r = agent.check_repo("x/y", agent.dt.datetime.now())
        self.assertEqual((r["ok"], r["failed"]), (1, 2))
        self.assertEqual([(b["workflow"], b["step"]) for b in r["broken"]], [("b", "upload")])

    def test_groq_backup_and_counts(self):
        good = Resp({"choices": [{"message": {"content": "ok"}}]})
        state = {"date": "2026-12-27", "gemini": {}}
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY_1": "a", "GROQ_API_KEY": "b"}, clear=True), \
             mock.patch.object(agent.requests, "post", side_effect=[Resp(ok=False), good]):
            self.assertEqual(agent.ask_ai("p", {"gemini_model": "g", "groq_model": "q"}, state), "ok")
        self.assertEqual(state["gemini"]["2026-12-27"], {"calls": 1, "tokens": 0, "failed": 1})

    def test_full_report_without_failures_uses_no_ai(self):
        res = {"ok": 1, "failed": 0, "broken": [], "recent": {}, "minutes": 5}
        with tempfile.TemporaryDirectory() as d, \
             mock.patch.object(agent, "STATE", Path(d) / "s.json"), \
             mock.patch.object(agent, "check_repo", return_value=res), \
             mock.patch.object(agent, "views", return_value={}), \
             mock.patch.object(agent, "buffer_text", return_value=""), \
             mock.patch.object(agent, "token_text", return_value=""), \
             mock.patch.object(agent, "send") as send, \
             mock.patch.object(agent, "ask_ai") as ai:
            agent.main(); agent.main()
        self.assertEqual((ai.call_count, send.call_count), (0, 2))
        self.assertNotIn("आज का प्लान", send.call_args[0][0])
        self.assertIn("कुल लगभग 40 मिनट", send.call_args[0][0])

    def test_why_known_then_ai_cap(self):
        state = {"why": {}, "ai_calls": 0}
        jobs = {"jobs": [{"id": 1, "conclusion": "failure"}]}
        with mock.patch.object(agent, "gh", return_value=jobs), \
             mock.patch.object(agent, "ask_ai", return_value="कारण") as ai:
            with mock.patch.object(agent, "job_log", return_value="x invalid_grant"):
                self.assertIn("token", agent.why_failed("o/r", {"id": 1, "jobs_url": "j"}, self.cfg(), state))
            with mock.patch.object(agent, "job_log", return_value="weird boom token=abcdefgh123"):
                for i in range(2, 8):
                    agent.why_failed("o/r", {"id": i, "jobs_url": "j"}, self.cfg(), state)
        self.assertEqual(ai.call_count, 3)
        self.assertNotIn("abcdefgh123", ai.call_args[0][0])

    def test_scan_logs(self):
        res = [{"recent": {"w": [{"jobs_url": "j"}]}}]
        log = "t invalid_grant\nt gemini error 429\n\x1b[36;1mecho RESOURCE_EXHAUSTED"
        with mock.patch.object(agent, "gh", return_value={"jobs": [{"id": 1}]}), \
             mock.patch.object(agent, "job_log", return_value=log):
            got = agent.scan_logs({"channels": [{"name": "A", "repo": "o/r"}]}, res)
        self.assertEqual(got, (["A"], {"A": 1}, 1, 0))

    def test_buffer_ignores_gemini_warning(self):
        self.assertIsNone(agent.BUFFER_ERROR.search("📨 ⚠️ Gemini Key #1 (x) fail, agla try ho raha hai..."))
        self.assertTrue(agent.BUFFER_ERROR.search("📨 ❌ Reel GitHub Release me upload nahi hui"))

    def test_scheduled_sends_once(self):
        with tempfile.TemporaryDirectory() as d, \
             mock.patch.object(agent, "STATE", Path(d) / "s.json"), \
             mock.patch.object(agent, "wait_until_five"), \
             mock.patch.object(agent, "report", return_value="r"), \
             mock.patch.object(agent, "send") as send, \
             mock.patch.dict(os.environ, {"AGENT_SCHEDULED": "true"}):
            agent.main(); agent.main()
        self.assertEqual(send.call_count, 1)

    def test_yt_check_formats(self):
        import yt_check
        tok = json.dumps({"client_id": "i", "client_secret": "s", "refresh_token": "r"})
        for env in ({"YT_TOKEN_JSON": tok}, {"YOUTUBE_TOKEN": tok},
                    {"YT_TOKEN": "r", "YT_CLIENT": '{"installed":{"client_id":"i","client_secret":"s"}}'},
                    {"YT_CLIENT_ID": "i", "YT_CLIENT_SECRET": "s", "YT_REFRESH_TOKEN": "r"}):
            with mock.patch.dict(os.environ, env, clear=True):
                self.assertEqual(yt_check.credentials(), {"client_id": "i", "client_secret": "s", "refresh_token": "r"}, env)

    def test_month_reset(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "s.json"
            p.write_text(json.dumps({"date": "2026-12-31", "minutes": {"2026-12-31": 9}, "gemini": {}}))
            with mock.patch.object(agent, "STATE", p):
                self.assertEqual(agent.load_state("2027-01-01")["minutes"], {})

    def cfg(self):
        return json.loads((agent.HERE / "config.json").read_text(encoding="utf-8"))

    def test_retry_only_safe_steps_once(self):
        def b(i, step, attempt=1):
            return {"id": i, "step": step, "attempt": attempt, "workflow": "w", "url": "u"}
        res = [{"broken": [b(1, "Install Python packages"), b(2, "Upload reel to Buffer"),
                           b(3, "Video banao aur YouTube pe upload karo"), b(4, "Python setup", 2),
                           b(5, "पता नहीं चला")]}]
        state = {"retried": [], "retries": 0}
        with mock.patch.object(agent, "post_github", return_value=201) as post:
            agent.safe_retry(self.cfg(), res, state)
            agent.safe_retry(self.cfg(), res, state)
        self.assertEqual(post.call_count, 1)

    def test_run_limit_and_unknown(self):
        state = {"runs": {}}
        with mock.patch.object(agent, "gh", return_value={"default_branch": "main"}), \
             mock.patch.object(agent, "post_github", return_value=204) as post:
            for _ in range(3):
                agent.run_channel(self.cfg(), "techglow", state)
            agent.run_channel(self.cfg(), "sg", state)
            agent.run_channel(self.cfg(), "xyz", state)
        self.assertEqual(post.call_count, 2)
        self.assertEqual(post.call_args[0][1], {"ref": "main", "inputs": {"auto": "true"}})

    def test_buffer_problem(self):
        def jobs(step, result):
            return {"jobs": [{"id": 1, "name": "run", "steps": [{"name": step, "conclusion": result}]}]}
        cases = [("Upload reel to Buffer", "success", "t 📨 ✅ Reel Buffer me queue ho gayi", None),
                 ("Upload reel to Buffer", "success", "t 📨 ❌ Buffer post fail (x):", "📨 ❌ Buffer post fail (x):"),
                 ("Buffer से पोस्ट", "failure", "t ❌ facebook (Tech): Buffer 403: no", "❌ facebook (Tech): Buffer 403: no"),
                 ("Buffer से पोस्ट", "failure", None, "Buffer वाला step फ़ेल हुआ"),
                 ("Run", "success", "ERROR Buffer fail Tech: 403", "Buffer fail Tech: 403"),
                 ("Run", "success", "BUFFER_ACCESS_TOKEN nahi hai, Buffer skip", None)]
        for step, result, log, want in cases:
            with mock.patch.object(agent, "gh", return_value=jobs(step, result)), \
                 mock.patch.object(agent, "job_log", return_value=log):
                self.assertEqual(agent.buffer_problem("o/r", {"jobs_url": "j"}), want)

    def test_split(self):
        parts = agent.split("क" * 50 + "\n" + "ख" * 50, 60)
        self.assertEqual(len(parts), 2)
        self.assertTrue(all(len(p) <= 60 for p in parts))

    def test_listener_owner_only(self):
        env = {"TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_CHAT_ID": "7", "GH_PAT": "p", "GITHUB_REPOSITORY": "o/r"}
        ups = {"result": [{"update_id": 1, "message": {"text": "/run bk", "chat": {"id": 99}}},
                          {"update_id": 2, "message": {"text": "/run bk", "chat": {"id": 7}}}]}
        with mock.patch.dict(os.environ, env):
            sys.path.insert(0, str(agent.HERE / "host"))
            import telegram_listener as tl
        with mock.patch.object(tl, "get_offset", return_value=0), mock.patch.object(tl, "save_offset"), \
             mock.patch.object(tl.requests, "get", return_value=Resp(ups)), \
             mock.patch.object(tl, "send_message"), \
             mock.patch.object(tl, "trigger_agent", return_value=True) as trig:
            tl.main()
        trig.assert_called_once_with({"command": "run", "channel": "bk"})


unittest.main()
