import os
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import Mock,patch
from pathlib import Path
from jarvis.workspace import plan
from jarvis.companion import Navigator,Practice,highlights
from markx import Session

class Followups(unittest.TestCase):
    def setUp(self):
        root=TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.s=Session(Path(root.name))
        self.s.mode="Autopilot"

    def test_chain(self):
        self.assertEqual(plan("open example.org then links then follow 2"),[("open","example.org"),("links",""),("follow","2")])
        self.assertEqual(plan("jarvis page padho"),[("readpage","")])
        self.assertEqual(plan("जार्विस पहला लिंक खोलो"),[("follow","1")])
        self.assertEqual(plan("linux quiz"),[("quiz","")])
        with self.assertRaises(ValueError): plan("tab 0")

    def test_private(self):
        for x in ("links","readpage","follow 1","findtext hello","down","tab 2","play"):
            with self.assertRaisesRegex(ValueError,"Private mode"): self.s.run(x)

    def test_disabled(self):
        self.s.private=False
        self.s.disabled={"links"}
        with self.assertRaisesRegex(ValueError,"Disabled"): self.s.run("links")

    def test_pick(self):
        p=Mock()
        p.url="https://example.org"
        p.is_closed.return_value=False
        p.locator.return_value.evaluate_all.return_value=[["Mail","mailto:x"],["One","https://one.test"],["Duplicate","https://one.test"]]
        n=Navigator()
        n.select(p)
        text=n.act("links","",Mock(),lambda:None)
        self.assertEqual(text,"1. One • one.test")
        self.assertEqual(n.target("1")[1],"https://one.test")
        with self.assertRaises(ValueError): n.target("2")
        p.url="https://another.test"
        with self.assertRaisesRegex(ValueError,"changed"): n.target("1")

    def test_extract(self):
        self.assertIn("block devices",highlights("Linux lists block devices. It can show mount points."))
        with self.assertRaises(ValueError): highlights("")

    def test_reading_context(self):
        self.s.private=False
        with patch.object(self.s,"allow"),patch.object(self.s.actions.nav,"act",return_value="A test about the Linux kernel."),patch("markx.time.sleep"):
            self.s.run("readpage")
            self.s.run("health")
            self.s.run("highlights")
            self.assertIn("Linux kernel",self.s.actions.last)
            self.s.run("tab 1")
            self.assertEqual(self.s.actions.source,"")

    def test_retry_only_tail(self):
        with patch.object(self.s.actions,"execute",side_effect=["report",ValueError("unavailable"),"recovered","finished"]) as exe:
            with self.assertRaisesRegex(ValueError,"unavailable"): self.s.run("health then processes then storage")
            self.s.run(None)
            self.assertEqual([call.args[0] for call in exe.call_args_list],["health","processes","processes","storage"])
            self.assertIsNone(self.s.retry)

    def test_no_retry_after_move(self):
        with patch.object(self.s,"allow"),patch.object(self.s.actions,"preview"),patch.object(self.s.actions,"execute",side_effect=ValueError("failed")):
            with self.assertRaises(ValueError): self.s.run("organize")
            self.assertIsNone(self.s.retry)

    def test_quiz(self):
        q=Practice()
        self.assertIn("inode",q.run("quiz",""))
        self.assertIn("1/1",q.run("answer","C"))
        with self.assertRaises(ValueError): q.run("answer","C")
        q.run("quiz","")
        q.run("answer","B")
        self.assertIn("systemctl status nginx",q.run("score",""))

    @unittest.skipUnless(os.getenv("MARKX_UI_TEST"),"Requires Chromium")
    def test_visible_links(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            b=pw.chromium.launch()
            context=b.new_context()
            context.route("https://example.test/**",lambda route:route.fulfill(content_type="text/html",body='<title>Lab</title><a href="/notes">Read Linux notes</a>'))
            page=context.new_page()
            page.goto("https://example.test/")
            n=Navigator()
            n.select(page)
            def act(k,v=""): return n.act(k,v,context,lambda:None)
            self.assertIn("Linux notes",act("links"))
            self.assertIn("/notes",act("follow","1"))
            self.assertIn("Lab",act("tabs"))
            self.assertIn("Lab",act("tab","1"))
            self.assertIn("Linux",act("readpage"))
            self.assertIn("Linux",act("findtext","Linux"))
            b.close()
