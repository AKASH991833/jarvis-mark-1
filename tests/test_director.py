import os
import time
import tempfile
import unittest
from unittest.mock import patch,Mock
from pathlib import Path
from jarvis import director
from jarvis.workspace import plan
from markx import Session

class DirectorTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.s=Session(Path(tmp.name))

    def test_reel(self):
        for cmd in ["Jarvis, YouTube pe Linux search karo aur naye tab mein Canva kholo",
                    "search Linux on youtube then open Canva",
                    "youtube linux then canva kholo"]:
            self.assertEqual(plan(cmd),[("youtube","linux"),("open","https://www.canva.com/")])
        self.assertEqual(plan("यूट्यूब पर लिनक्स सर्च करो और नई टैब में कैनवा खोलो")[0],("youtube","लिनक्स"))

    def test_no_followup_actions(self):
        self.s.followup=True
        self.s.until=time.monotonic()+8
        self.s.dispatch("open youtube then organize")
        text=self.s.events.get_nowait()[1]
        self.assertEqual(plan(text),[("ask","open youtube then organize")])
        self.s.until=0
        self.s.dispatch("open youtube")
        self.assertTrue(self.s.events.empty())

    def test_lock_drops_context(self):
        self.s.vault.unlock("sample passphrase")
        self.s.actions.provider=("Gemini","fake","example")
        self.s.actions.source="test"
        self.s.control("lock")
        self.assertFalse(self.s.actions.source)
        self.assertFalse(self.s.actions.provider[1])
        self.assertIsNone(self.s.actions.vault.box)

    def test_private(self):
        with patch("jarvis.director.online") as call:
            with self.assertRaisesRegex(ValueError,"Private"):
                self.s.run("cloud explain LVM")
            call.assert_not_called()

    def test_approval(self):
        self.s.mode="Autopilot"
        self.s.private=False
        self.s.actions.provider=("Groq","sample","model")
        with patch.object(self.s,"allow") as consent,patch("jarvis.director.online",return_value="ok") as call:
            self.s.run("cloud what is swap")
            consent.assert_called_once()
            call.assert_called_once_with("Groq","sample","model","what is swap")

    def test_stale_window(self):
        w=Mock(handle=11)
        w.process_id.return_value=7
        w.window_text.return_value="changed"
        d=director.Desktop()
        d.items=[(w,11,7,"old")]
        with self.assertRaises(ValueError): d.act("maximize","1",lambda:None)
        w.maximize.assert_not_called()

    def test_search_redirect(self):
        p=Mock()
        p.url="https://another.test/"
        with self.assertRaisesRegex(ValueError,"changed sites"):
            director.visible_youtube(p,"hello",lambda:None,lambda msg:None)
        p.locator.assert_not_called()

    def test_stop_before_submit(self):
        p=Mock()
        p.url="https://www.youtube.com/"
        def stop(): raise InterruptedError()
        with self.assertRaises(InterruptedError):
            director.visible_youtube(p,"hello",stop,lambda msg:None)
        p.locator.assert_not_called()

    def test_voice_interrupt(self):
        self.s.busy=True
        self.s.dispatch("jarvis pause")
        self.assertTrue(self.s.pause.is_set())
        self.s.dispatch("jarvis resume")
        self.assertFalse(self.s.pause.is_set())
        self.s.dispatch("जार्विस रुक जाओ")
        self.assertTrue(self.s.cancel.is_set())

    def test_disabled(self):
        self.s.disabled={"look"}
        with self.assertRaisesRegex(ValueError,"Disabled"): self.s.run("screen samjhao")

    @unittest.skipUnless(os.getenv("MARKX_UI_TEST"),"Chromium required")
    def test_two_tab_fixture(self):
        from playwright.sync_api import sync_playwright
        from jarvis.workspace import inspect_page
        with sync_playwright() as pw:
            b=pw.chromium.launch()
            c=b.new_context()
            def route(req):
                html='<title>Lab</title><form action="/results"><input name="search_query"></form>'
                if "/results?" in req.request.url: html='<ytd-video-renderer>Linux</ytd-video-renderer>'
                req.fulfill(content_type="text/html",body=html)
            c.route("**/*",route)
            p=c.new_page()
            self.assertIn("linux",director.visible_youtube(p,"linux",lambda:None,lambda msg:None))
            inspect_page(c.new_page(),director.SITES["canva"])
            self.assertEqual(len(c.pages),2)
            self.assertIn("search_query=linux",p.url)
            b.close()
