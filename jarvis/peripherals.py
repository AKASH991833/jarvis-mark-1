"""Optional inputs. Gestures can pause or cancel, never approve."""
import time
import queue
import os
import subprocess
import threading

def gestures(session):
    camera=None
    try:
        import cv2
        import mediapipe as mp
        camera=cv2.VideoCapture(0)
        if not camera.isOpened(): raise RuntimeError("Camera unavailable")
        last,count=None,0
        with mp.solutions.hands.Hands(max_num_hands=1,min_detection_confidence=.75) as hands:
            while session.camera:
                ok,frame=camera.read()
                if not ok: break
                marks=hands.process(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).multi_hand_landmarks
                key=None
                if marks:
                    points=marks[0].landmark
                    fingers=sum(points[i].y < points[i-2].y for i in (8,12,16,20))
                    key={0:"stop",4:"pause"}.get(fingers)
                count=count+1 if key==last else 1
                last=key
                if key and count==9: session.control(key)
                cv2.imshow("JARVIS camera - Esc to end",cv2.flip(frame,1))
                if cv2.waitKey(10)==27: break
    except Exception as exc: session.emit("line","Camera: "+str(exc))
    finally:
        if camera is not None:
            camera.release()
            cv2.destroyAllWindows()
        session.camera=False
        session.emit("camera",False)

def watch(session):
    from .workspace import vitals
    alerted=set()
    while not session.closing:
        try:
            stats=vitals()
            for key,limit in {"cpu":95,"ram":90,"disk":90}.items():
                if stats[key]>=limit:
                    if key not in alerted: session.emit("line",f"High {key.upper()} usage • {stats[key]}%")
                    alerted.add(key)
                else: alerted.discard(key)
            now=time.strftime("%H:%M")
            if not session.locked and not session.busy and session.vault.box:
                for name,at in list(session.vault.data.get("schedule",{}).items()):
                    if now==at and session.fired.get(name)!=time.strftime("%Y-%m-%d"):
                        session.fired[name]=time.strftime("%Y-%m-%d")
                        session.emit("line","Routine due • "+name)
                        session.submit("run "+name)
                        break
        except OSError: pass
        time.sleep(5)

def terminal(command,check,emit,cwd):
    """Stream a fixed diagnostic into Live activity and terminate on cancellation."""
    process=subprocess.Popen(command,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                             text=True,errors="replace",shell=False)
    lines=queue.Queue()
    def collect():
        try:
            for line in process.stdout: lines.put(line.rstrip())
        finally: lines.put(None)
    threading.Thread(target=collect,daemon=True).start()
    end=time.monotonic()+30
    output=[]
    try:
        while True:
            check()
            if time.monotonic()>end: raise TimeoutError("Diagnostic timed out")
            try: line=lines.get(timeout=.1)
            except queue.Empty: continue
            if line is None: break
            if len(output)<150:
                output.append(line)
                if len(output)%8==0: emit("line","\n".join(output[-8:]))
        if process.wait(timeout=3): raise ValueError("\n".join(output[-4:]) or "Diagnostic failed")
        return "\n".join(output[(len(output)//8)*8:]) or "Command complete"
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        process.stdout.close()

def phone_control(message,owner,since):
    """Only accept a fresh private message from the configured user."""
    chat=message.get("chat",{})
    if not owner or chat.get("type")!="private": return None
    if str(chat.get("id"))!=owner or str(message.get("from",{}).get("id"))!=owner: return None
    if message.get("date",0)<max(since,time.time()-60): return None
    return {"/stop":"stop","/pause":"pause","/take":"take"}.get(message.get("text",""))

def phone_listener(session):
    from .remote import _poll, OWNER, TOKEN
    if not OWNER() or not TOKEN():
        while not session.phone and not session.closing: time.sleep(.5)
        session.emit("line","Set TELEGRAM_CHAT_ID and TELEGRAM_BOT_TOKEN before enabling phone controls")
        return
    since=int(time.time())
    while not session.closing:
        if session.private or not session.phone:
            since=int(time.time())
            time.sleep(.5)
            continue
        for update in _poll(timeout=5):
            action=phone_control(update.get("message",{}),OWNER(),since)
            if action and session.phone and not session.private:
                session.control(action)
                session.emit("line","Phone • "+action)
        time.sleep(.5)
