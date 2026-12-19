import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

from markx import Session
from jarvis.workspace import plan, Vault, LABELS
from jarvis.studio import checked_plan, SAFE

class StudioTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.s=Session(self.root)
        self.s.mode="Autopilot"
        self.a=self.s.actions
        self.a.folder=self.root
        self.st=self.a.studio
        self.call=self.a.execute

    def test_commands(self):
        self.assertEqual(plan("Jarvis 5 minute baad yaad dilana file aur backup"),[("remind","5 file aur backup")])
        self.assertEqual(plan("१० मिनट का टाइमर लगाओ"),[("timer","१०")])
        self.assertEqual(plan("मेरे काम दिखाओ"),[("tasks","")])
        self.assertEqual(plan("todo tea then coffee"),[("todo","tea then coffee")])
        self.assertTrue(SAFE<=LABELS.keys())

    def test_tasks(self):
        with self.assertRaises(ValueError): self.call("tasks","")
        self.s.vault.unlock("sample passphrase")
        self.call("todo","practice storage")
        self.call("done","1")
        self.assertNotIn("practice storage",self.call("brief",""))
        self.call("reopen","1")
        self.assertIn("practice storage",self.call("brief",""))
        db=Vault(self.s.vault.path)
        self.assertNotIn(b"practice storage",db.path.read_bytes())
        db.unlock("sample passphrase")
        self.assertFalse(db.data["tasks"][0]["done"])

    def test_failed_write(self):
        self.s.vault.unlock("sample passphrase")
        with patch.object(self.s.vault,"save",side_effect=OSError):
            with self.assertRaises(OSError): self.call("todo","bad")
        self.assertEqual(self.call("tasks",""),"No tasks")

    def test_reminders(self):
        self.s.vault.unlock("sample passphrase")
        self.call("remind","5 backup")
        due=self.s.vault.data["alerts"][0]["at"]
        self.assertFalse(list(self.st.alerts(self.s.vault,due-1)))
        self.assertEqual(list(self.st.alerts(self.s.vault,due)),["Reminder • backup"])
        self.assertFalse(list(self.st.alerts(self.s.vault,due+1)))
        self.call("dismiss","1")
        self.assertEqual(self.call("agenda",""),"No reminders")

    def test_timer(self):
        with self.assertRaises(ValueError): self.call("timer","0")
        self.call("timer","15")
        self.assertEqual(list(self.st.alerts(self.s.vault,self.st.deadline)),["Focus session complete"])
        self.assertFalse(self.st.deadline)

    def test_retrieval(self):
        for name,body in [("first","Learn LVM"),("second","LVM snapshots")]:
            p=self.root/(name+".md")
            p.write_text(body)
            self.call("index",str(p))
        self.assertIn("second.md",self.call("lookup","LVM").lower())
        with patch("jarvis.workspace.local_chat",return_value="Read [1.1]") as model:
            self.assertIn("[2.1]",self.call("consult","what is LVM"))
            self.assertIn("Learn LVM",model.call_args.args[1])
        self.call("unindex","1")
        self.assertNotIn("first",self.call("sources",""))
        self.s.clear_context()
        self.assertFalse(self.st.shelf)

    def test_log(self):
        p=self.root/"demo.log"
        p.write_text("INFO start\nERROR failure\nerror again\nWARNING retry")
        self.assertIn("ERROR 2",self.call("logcheck",str(p)))

    def test_duplicates(self):
        for name in ("a","b","c"): (self.root/name).write_text("x" if name!="c" else "y")
        self.assertIn("1 duplicate groups",self.call("duplicates",""))
        self.assertEqual(len(list(self.root.iterdir())),3)
        self.assertIn("MB",self.call("topfiles",""))

    def test_no_generated_commands(self):
        for bad in ['["app"]','["health","open"]','[]','["health then files"]','{}', '["health",42]']:
            with self.assertRaises(ValueError): checked_plan(bad)

    def test_plan_approval(self):
        with patch("jarvis.workspace.local_chat",return_value='["health","processes"]'):
            self.call("draft","pc slow")
        self.s.allow=Mock()
        self.s.mode="Guide"
        self.s.run("startplan")
        self.assertFalse(self.st.timeline)
        self.s.mode="Autopilot"
        self.s.disabled={"processes"}
        with self.assertRaises(ValueError): self.s.run("startplan")
        self.assertFalse(self.st.timeline)
        self.s.disabled.clear()
        self.s.run("startplan")
        self.s.allow.assert_called_once()
        self.assertEqual(len(self.st.timeline),2)
        with self.assertRaises(ValueError): self.s.run("startplan")

    def test_export(self):
        self.a.last="password=hidden"
        with patch.object(Path,"home",return_value=self.root):
            self.call("export","")
        self.assertNotIn("hidden",next(self.root.rglob("*.txt")).read_text(encoding="utf8"))

    def test_pair_validation(self):
        with self.assertRaises(ValueError): self.a.preview("split","1 1")
