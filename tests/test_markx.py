import unittest
from unittest.mock import patch, Mock
from pathlib import Path
import os
import time
import tempfile
from jarvis.workspace import Actions, plan, Vault, site, vitals, masked, inspect_page, read_document
from jarvis import agent,bus
from markx import Session

class Core(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.v=Vault(self.root/"vault.enc")
        self.a=Actions(self.v,lambda:None,lambda *args:None)
        self.a.folder=self.root
    def test_terminal(self):
        from jarvis.peripherals import terminal
        import sys
        self.assertIn("Python",terminal([sys.executable,"--version"],lambda:None,lambda *args:None,self.root))
    def test_hinglish(self):
        self.assertEqual(plan("Jarvis, notepad kholo aur calculator kholo"),[("app","notepad"),("app","calculator")])
        self.assertEqual(plan("chrome kholke google pe linux search karo"),[("search","linux")])
    def test_planner_reaches_model(self):
        with patch.object(agent,"gen",return_value='[{"action":"wait","seconds":1}]') as generate:
            self.assertEqual(agent.plan_steps("custom request")[0]["action"],"wait")
            generate.assert_called_once()
    def test_stop_on_failure(self):
        with patch.object(bus,"locked",False),patch.object(bus,"stop",False),patch.object(agent,"_run_step",side_effect=RuntimeError("missing")) as step:
            self.assertIn("Stopped",agent.execute([{"action":"wait","seconds":1}]*2,dry_run=False))
            step.assert_called_once()
    def test_no_unknown_chain(self):
        with self.assertRaises(ValueError): plan("health then unknown")
        with self.assertRaises(ValueError): plan(" then ".join(["health"]*9))
    def test_urls(self):
        for address in ["file:///home","http://example.com","https://user:pass@example.org"]:
            with self.assertRaises(ValueError): site(address)
    def test_no_battery(self):
        with patch("psutil.sensors_battery",side_effect=OSError(),create=True):
            self.assertIsNone(vitals()["battery"])
    def test_mask(self):
        self.assertNotIn("secretvalue",masked("password=secretvalue"))
    def test_page(self):
        page=Mock()
        page.title.return_value="Guide"
        page.url="https://example.org"
        self.assertIn("Guide",inspect_page(page,page.url))
        page.goto.return_value.ok=False
        with self.assertRaises(ValueError): inspect_page(page,page.url)
    def test_encrypted_notes(self):
        self.v.unlock("test passphrase")
        self.a.execute("learn","name = secretvalue")
        self.assertNotIn(b"secretvalue",self.v.path.read_bytes())
        from cryptography.fernet import InvalidToken
        vault=Vault(self.v.path)
        with self.assertRaises(InvalidToken): vault.unlock("wrong passphrase")
        vault.unlock("test passphrase")
        self.assertEqual(vault.data["notes"]["name"],"secretvalue")
    def test_teach(self):
        self.v.unlock("test passphrase")
        self.a.execute(*plan("teach stats = health then processes")[0])
        self.assertEqual(plan("run stats",self.v.data["skills"]),plan("health then processes"))
        with self.assertRaises(ValueError): plan("teach sample = organize")
    def test_files(self):
        self.v.unlock("test passphrase")
        p=self.root/"test.txt"
        p.write_text("hello")
        self.assertIn("test.txt",self.a.preview("organize",""))
        self.a.execute("organize","")
        self.assertFalse(p.exists())
        self.a.execute("undo","")
        self.assertEqual(read_document(str(p)),"hello")
    def test_no_overwrite(self):
        self.v.unlock("test passphrase")
        p=self.root/"test.txt"
        p.write_text("one")
        self.a.preview("organize","")
        d=self.root/"Documents"
        d.mkdir()
        (d/p.name).write_text("two")
        with self.assertRaises(ValueError): self.a.execute("organize","")
        self.assertEqual(p.read_text(),"one")
    def test_guide(self):
        s=Session(self.root)
        s.mode="Guide"
        with patch.object(s.actions,"execute") as action:
            s.run("health")
            action.assert_not_called()
    def test_private(self):
        s=Session(self.root)
        with self.assertRaises(ValueError): s.run("search test")
    def test_approval_cancel(self):
        s=Session(self.root)
        with patch.object(s.actions,"execute") as execute:
            s.submit("system")
            for _ in range(100):
                if s.waiting: break
                time.sleep(.01)
            self.assertTrue(s.waiting)
            s.control("take")
            for _ in range(100):
                if not s.busy: break
                time.sleep(.01)
            self.assertFalse(s.busy)
            execute.assert_not_called()
    def test_schedule(self):
        self.v.unlock("test passphrase")
        self.a.execute(*plan("teach morning = health then processes")[0])
        self.a.execute(*plan("schedule 09:30 morning")[0])
        self.assertIn("09:30",self.a.execute("schedules",""))
        self.a.execute("forget","morning")
        self.assertFalse(self.v.data["schedule"])
    def test_real_diagnostics(self):
        self.assertIn("RAM",self.a.execute("health",""))
        self.assertIn("%",self.a.execute("processes",""))
    @unittest.skipUnless(os.getenv("MARKX_UI_TEST"),"Run with Playwright Chromium installed")
    def test_dashboard(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            b=pw.chromium.launch(headless=True)
            page=b.new_page()
            page.goto((Path(__file__).resolve().parents[1]/"markx.html").as_uri())
            page.get_by_text("Linux lab",exact=True).click()
            self.assertEqual(page.evaluate("exchange([])"),[["run","linux lab"]])
            page.evaluate("exchange([['plan',['System']],['approval',[3,'Continue?']]])")
            page.get_by_text("Allow once").click()
            self.assertEqual(page.evaluate("exchange([])"),[["approve",3]])
            s=Session(self.root)
            s.mode="Autopilot"
            s.run("health then processes")
            events=list(s.events.queue)
            page.evaluate("ev => exchange(ev)",[["metrics",vitals()],*events])
            self.assertEqual(page.locator("#count").inner_text(),"2 / 2")
            self.assertIn("RAM",page.locator("#log").inner_text())
            page.evaluate("exchange([['finished',true]])")
            for width,height in [(1280,720),(1366,768),(1920,1080),(1536,864),(1024,640)]:
                page.set_viewport_size({"width":width,"height":height})
                self.assertTrue(page.evaluate("""() => {
                    const rect = sel => document.querySelector(sel).getBoundingClientRect()
                    return rect('.dock').bottom <= innerHeight &&
                        rect('.sensors').bottom <= rect('.dock').top &&
                        rect('.feed').bottom <= rect('.dock').top &&
                        rect('canvas').height > 160 &&
                        document.documentElement.scrollWidth <= innerWidth
                }"""),(width,height))
            page.set_viewport_size({"width":1536,"height":864})
            page.keyboard.press("Control+k")
            self.assertTrue(page.locator("#quick").is_visible())
            page.get_by_role("button",name="Find…",exact=True).click()
            self.assertEqual(page.locator("#entry").input_value(),"findtext ")
            page.locator("#entry").fill("")
            page.evaluate("() => new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true))))")
            page.locator("#studioOpen").click()
            page.get_by_role("button",name="New task…").click()
            self.assertEqual(page.locator("#entry").input_value(),"todo Practice Linux")
            page.locator("#entry").fill("")
            page.locator("#studioOpen").click()
            page.get_by_role("button",name="Add file",exact=True).click()
            self.assertEqual(page.evaluate("exchange([])"),[["pick","index"]])
            page.evaluate("exchange([['countdown',65]])")
            self.assertIn("1:05",page.locator("#studioOpen").inner_text())
            page.evaluate("exchange([['countdown',0]])")
            page.screenshot(path="dashboard-preview.png",full_page=True)
            b.close()

class OptionalFeatures(unittest.TestCase):
    def test_private_phone(self):
        from jarvis.peripherals import phone_control
        msg=dict(chat=dict(type="private",id=42),date=time.time(),text="/stop")
        msg["from"]={"id":42}
        self.assertEqual(phone_control(msg,"42",0),"stop")
        self.assertIsNone(phone_control(msg,"43",0))
        msg["text"]="/approve"
        self.assertIsNone(phone_control(msg,"42",0))
        msg["text"]="/stop"
        msg["date"]-=120
        self.assertIsNone(phone_control(msg,"42",0))
    def test_compare(self):
        self.assertEqual(plan("compare example.org example.com")[0][0],"compare")
        with self.assertRaises(ValueError): plan("compare example.org")
    def test_server_requires_web(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,"Private mode"): Session(Path(tmp)).run("server")
