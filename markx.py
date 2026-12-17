"""Desktop launcher. The trusted dashboard and external pages use separate browsers."""
import os
import queue
import threading
import time
import multiprocessing as mp
from pathlib import Path
from jarvis.workspace import (Actions,Vault,vitals,plan,masked,browser_options,
                              NETWORK,LOCAL,PROTECTED,LABELS,config,WINDOWS)

def panel(commands,updates):
    import tkinter as tk
    root=tk.Tk()
    root.title("JARVIS • LIVE")
    root.attributes("-topmost",True)
    root.geometry("340x126-16+48")
    root.configure(bg="#081829")
    root.protocol("WM_DELETE_WINDOW",lambda:commands.put("take"))
    label=tk.Label(root,bg="#081829",fg="#73f8ec",wraplength=320,font=("Segoe UI",11))
    label.pack(pady=12)
    row=tk.Frame(root,bg="#081829")
    row.pack()
    for name,key in [("Pause","pause"),("Resume","resume"),("Take control","take"),("Stop","stop")]:
        tk.Button(row,text=name,command=lambda k=key:commands.put(k),bg="#15344b",fg="white").pack(side="left",padx=2)
    def refresh():
        while True:
            try: item=updates.get_nowait()
            except queue.Empty: break
            if item=="close": return root.destroy()
            if item: label.config(text=item); root.deiconify()
            else: root.withdraw()
        root.after(100,refresh)
    root.withdraw()
    refresh()
    root.mainloop()

class Session:
    def __init__(self,folder,overlay=None):
        self.events=queue.Queue()
        self.jobs=queue.Queue()
        self.cancel=threading.Event()
        self.pause=threading.Event()
        self.approval=threading.Event()
        self.waiting=False
        self.busy=False
        self.locked=False
        self.overlay=overlay
        self.vault=Vault(folder/"markx.enc")
        self.actions=Actions(self.vault,self.check,self.emit)
        self.phone=False
        self.camera=False
        self.closing=False
        self.fired={}
        self.voice=False
        self.last=""
        self.retry=None
        self.ticket=0
        self.speaker=False
        self.mode="Assist"
        self.private=True
        self.disabled=set()
        threading.Thread(target=self.worker,daemon=True).start()

    def emit(self,key,value):
        self.events.put([key,value])
    def check(self):
        while self.pause.is_set() and not self.cancel.wait(.1): pass
        if self.cancel.is_set() or self.locked: raise InterruptedError()
    def control(self,key):
        if key=="lock":
            self.locked=not self.locked
            self.emit("lock",self.locked)
            if not self.locked: return
            self.voice=False
            self.camera=False
            self.emit("mic",False)
            self.emit("camera",False)
        if key in ("take","stop","lock"):
            self.cancel.set()
            self.pause.clear()
            self.approval.set()
            self.emit("state","Stopping" if self.busy else "Idle")
            if self.overlay: self.overlay.put("")
        if key=="pause" and self.busy:
            self.pause.set()
            self.emit("state","Paused")
        if key=="resume" and self.busy:
            self.pause.clear()
            self.emit("state","Working")
        if key=="approve" and self.waiting: self.approval.set()
    def submit(self,text,unlock=False):
        if self.busy or self.locked:
            self.emit("line","Busy or locked. Stop or unlock first.")
            return
        self.busy=True
        self.cancel.clear()
        self.pause.clear()
        self.ticket+=1
        self.jobs.put((text,unlock))
    def allow(self,label):
        self.ticket+=1
        self.approval.clear()
        self.waiting=True
        self.emit("approval",[self.ticket,label])
        try:
            self.check()
            if not self.approval.wait(90): raise InterruptedError()
            self.check()
        finally:
            self.waiting=False
            self.emit("approval","")
    def worker(self):
        while True:
            text,unlock=self.jobs.get()
            try:
                self.check()
                if unlock:
                    self.vault.unlock(text)
                    self.emit("line","Encrypted vault unlocked for this session")
                    self.emit("state","Ready")
                else: self.run(text)
            except InterruptedError:
                self.emit("state","Stopped")
                self.emit("line","Remaining steps cancelled")
            except Exception as e:
                self.emit("state","Error")
                self.emit("line",masked(str(e) or type(e).__name__)[:600] if not unlock else "Cannot unlock. Check passphrase (10+ characters).")
            finally:
                text=None
                if self.overlay: self.overlay.put("")
                self.busy=False
                self.emit("finished",True)
    def run(self,text):
        self.emit("state","Planning")
        retry=self.retry
        self.retry=None
        self.emit("retry","")
        if text is None:
            if not retry: raise ValueError("No failed step to retry")
            text,sequence=retry
        else:
            sequence=plan(text,self.vault.data["skills"])
        titles=[LABELS[k] for k,v in sequence]
        self.emit("plan",titles)
        if self.mode=="Guide":
            for k,v in sequence: self.emit("line",self.actions.preview(k,v) if k!="follow" else "Review link "+v)
            self.emit("state","Preview")
            return
        if self.private and any(k in NETWORK for k,v in sequence): raise ValueError("Private mode is on. Enable Web to visit a site.")
        for i,(k,v) in enumerate(sequence):
            self.check()
            if k in self.disabled or (k=="app" and v.lower() in self.disabled): raise ValueError("Disabled in permissions")
            self.emit("step",i)
            preview=self.actions.preview(k,v)
            if k in PROTECTED or (self.mode=="Assist" and k not in LOCAL):
                if self.overlay: self.overlay.put("")
                self.allow(preview)
                if k in {"screen","guide","monitor"}:
                    self.emit("line","Switch to your target window now • 4 seconds")
                    for _ in range(40): self.check(); time.sleep(.1)
            self.check()
            self.emit("state","Working")
            if self.overlay and k in NETWORK|{"files","app","organize","undo"}:
                self.overlay.put(f"{i+1}/{len(sequence)}  •  {LABELS[k]}")
            try:
                result=self.actions.execute(k,v)
                if not result: raise ValueError("Empty result")
            except InterruptedError:
                raise
            except Exception:
                if k in {"health","processes","storage","graphics","linux","developer","security","system","diff","readpage","links","findtext","tabs","highlights","about","summary","ask","translate","document","score","lesson"}:
                    self.retry=(text,sequence[i:])
                    self.emit("retry",f"Retry {i+1}/{len(sequence)} • {LABELS[k]}")
                raise
            if k in NETWORK|{"app","files"}:
                for _ in range(24):
                    self.check()
                    time.sleep(.1)
            self.check()
            if k in {"readpage","research","document"}: self.actions.source=result
            elif k in {"open","search","youtube","tab","follow"}: self.actions.source=""
            self.actions.last=result
            self.emit("result",masked(result) if k in {"screen","memory","document","research","ask","summary","translate","compare","about","highlights","readpage","findtext","tabs","links"} else result)
            self.emit("done",i)
        self.last=text
        self.emit("state","Complete")
        if self.speaker:
            import pyttsx3
            engine=pyttsx3.init()
            engine.say(masked(result)[:500] if k in ("ask","lesson","summary","translate") else "Task complete")
            engine.startLoop(False)
            try:
                while engine.isBusy():
                    if self.cancel.is_set(): engine.stop(); break
                    engine.iterate()
                    time.sleep(.03)
            finally: engine.endLoop()

    def listen(self):
        from jarvis import listen,bus
        bus.level=lambda v:self.emit("level",v)
        try:
            if not os.getenv("MARKX_WHISPER"): raise ValueError("Set MARKX_WHISPER to a local faster-whisper model folder first")
            from faster_whisper import WhisperModel
            model=WhisperModel(os.environ["MARKX_WHISPER"],device="cpu",compute_type="int8",local_files_only=True)
            import io
            while self.voice:
                wav=listen.record(max_wait=2,silence_end=.6)
                if not wav or not self.voice: continue
                segments,_=model.transcribe(io.BytesIO(wav),beam_size=1)
                msg=" ".join(s.text for s in segments).strip().lower().strip(".,!। ")
                if not self.voice: break
                if msg in ("jarvis pause","जार्विस रुको","jarvis pause task"): self.control("pause")
                elif msg in ("jarvis resume","जार्विस जारी रखो"): self.control("resume")
                elif msg in ("stop","jarvis stop","ruk jao","रुक जाओ","जार्विस रुक जाओ"): self.control("stop")
                elif msg.startswith(("jarvis ","जार्विस ")) and not self.busy:
                    self.emit("heard",msg)
        except Exception as e:
            self.emit("line",str(e))
        finally:
            self.voice=False
            self.emit("mic",False)

def run():
    from playwright.sync_api import sync_playwright
    commands,updates=mp.Queue(),mp.Queue()
    overlay=None
    if not os.getenv("MARKX_TEST"):
        overlay=mp.Process(target=panel,args=(commands,updates),daemon=True)
        overlay.start()
    session=Session(config.DATA_DIR,updates if overlay else None)
    from jarvis.peripherals import watch,gestures,phone_listener
    threading.Thread(target=phone_listener,args=(session,),daemon=True).start()
    threading.Thread(target=watch,args=(session,),daemon=True).start()
    if WINDOWS:
        def hotkey():
            import ctypes
            from ctypes import wintypes
            user=ctypes.windll.user32
            if not user.RegisterHotKey(None,1,0x4003,0x1B):
                session.emit("line","Global shortcut unavailable. Use Stop.")
                return
            msg=wintypes.MSG()
            while user.GetMessageW(ctypes.byref(msg),None,0,0)>0:
                if msg.message==0x0312: session.control("stop")
        threading.Thread(target=hotkey,daemon=True).start()
    with sync_playwright() as pw:
        chrome=pw.chromium.launch(**browser_options())
        page=chrome.new_page(no_viewport=True)
        url=Path(__file__).with_name("markx.html").as_uri()
        page.goto(url)
        page.on("dialog",lambda d:d.dismiss())
        tick=0
        try:
            while not page.is_closed() and page.url==url:
                if time.monotonic()>tick:
                    session.emit("metrics",vitals())
                    tick=time.monotonic()+1
                while True:
                    try: session.control(commands.get_nowait())
                    except queue.Empty: break
                events=[]
                while not session.events.empty(): events.append(session.events.get())
                if any(k=="approval" and v for k,v in events): page.bring_to_front()
                if any(k=="finished" for k,v in events) and not session.cancel.is_set(): page.bring_to_front()
                requests=page.evaluate("([expected,events]) => location.href===expected ? window.exchange(events) : []",[url,events])
                for key,arg in requests:
                    if key in ("run","unlock","replay"):
                        session.submit(session.last if key=="replay" else arg,key=="unlock")
                    elif key=="retry": session.submit(None)
                    elif key=="clear" and not session.busy:
                        session.actions.source=session.actions.last=session.last=""
                        session.actions.history.clear()
                        session.retry=None
                        session.emit("retry","")
                        session.emit("cleared",True)
                    elif key=="phone": session.phone=arg
                    elif key=="camera" and not session.locked:
                        session.camera=not session.camera
                        if session.camera: threading.Thread(target=gestures,args=(session,),daemon=True).start()
                    elif key=="voice" and not session.locked:
                        if not session.voice:
                            session.voice=True
                            threading.Thread(target=session.listen,daemon=True).start()
                        else: session.voice=False
                    elif key=="speaker": session.speaker=arg
                    elif key=="approve":
                        if arg==session.ticket: session.control(key)
                    elif key in ("mode","private","disabled"):
                        if not session.busy: setattr(session,key,set(arg) if key=="disabled" else arg)
                    elif key=="quit": return
                    else: session.control(key)
                page.wait_for_timeout(85)
        except Exception:
            if not page.is_closed(): raise
        finally:
            session.control("stop")
            session.closing=True
            session.camera=False
            session.voice=False
            updates.put("close")
            chrome.close()

if __name__=="__main__":
    mp.freeze_support()
    run()
