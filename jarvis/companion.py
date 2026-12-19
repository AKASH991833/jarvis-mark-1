"""Follow-ups are bound to a specific page or a local text snapshot."""
import re
from collections import Counter
from urllib.parse import urlsplit

WEB = {"links":"List page links", "follow":"Open selected link", "readpage":"Read current page",
       "findtext":"Highlight text", "down":"Scroll down", "up":"Scroll up", "tabs":"Browser tabs",
       "tab":"Show tab", "play":"Play media", "pausemedia":"Pause media"}
TOOLS = {**WEB, "checkup":"Check optional components", "highlights":"Key sentences", "about":"Ask about source",
         "quiz":"Linux practice", "answer":"Check answer", "score":"Practice score"}
ARGS = {"tab","follow","findtext","answer","about"}
ALIASES = {"page padho":"readpage","पेज पढ़ो":"readpage","read page":"readpage",
           "neeche karo":"down","नीचे करो":"down","upar karo":"up","ऊपर करो":"up",
           "links dikhao":"links","video roko":"pausemedia","video chalao":"play",
           "main points":"highlights","iska matlab":"about Explain this in Hinglish",
           "linux quiz":"quiz","पहला लिंक खोलो":"follow 1","doosra link kholo":"follow 2",
           "pehla link kholo":"follow 1","tabs dikhao":"tabs"}

def command(text):
    text=ALIASES.get(text.casefold(),text)
    key,_,arg=text.partition(" ")
    key=key.lower()
    if key not in TOOLS: return None
    if key in ARGS:
        if not arg.strip(): raise ValueError("Provide a value after "+key)
        if key in ("tab","follow") and not re.fullmatch(r"[1-9][0-9]?",arg):
            raise ValueError("Use a number from 1 to 99")
    elif arg: return None
    return key,arg.strip()

def highlights(source):
    sentences=[s.strip() for s in re.split(r"(?<=[.!?।])\s+|\n+",source) if len(s.strip())>=12]
    if not sentences: raise ValueError("Read a longer page or document first")
    words=[set(re.findall(r"[^\W\d_]{4,}",s.casefold())) for s in sentences]
    counts=Counter(w for group in words for w in group)
    best=sorted(range(len(words)),key=lambda i:sum(counts[w] for w in words[i])/max(1,len(words[i]))**.6,reverse=True)[:4]
    return "\n".join("• "+sentences[i][:350] for i in sorted(best))

class Navigator:
    def __init__(self):
        self.page=None
        self.options=[]
        self.origin=None
        self.open_tabs=[]

    def select(self,page):
        self.page=page
        self.options=[]
        self.origin=None

    def target(self,n):
        if not self.page or self.page.is_closed() or self.page.url!=self.origin:
            raise ValueError("Page changed. Run links again.")
        if not 1<=int(n)<=len(self.options): raise ValueError("Choose a listed link")
        return self.options[int(n)-1]

    def act(self,key,value,context,check):
        from .workspace import site,inspect_page
        if context is None: raise ValueError("Open a website in Mark X first")
        if key=="tabs":
            self.open_tabs=[p for p in context.pages if not p.is_closed()][:99]
            return "\n".join(f"{i}. {p.title()[:85]} • {urlsplit(p.url).hostname}" for i,p in enumerate(self.open_tabs,1)) or "No tabs"
        if key=="tab":
            if not 1<=int(value)<=len(self.open_tabs): raise ValueError("Run tabs and pick a number")
            selected=self.open_tabs[int(value)-1]
            if selected.is_closed(): raise ValueError("Tab closed. Run tabs again.")
            self.select(selected)
        p=self.page
        if not p or p.is_closed(): raise ValueError("Open a page or use tabs to choose one")
        site(p.url)
        check()
        p.bring_to_front()
        if key=="tab": return p.title() or p.url
        if key=="links":
            self.options=[]
            self.origin=p.url
            rows=p.locator("a[href]").evaluate_all("""nodes => nodes.slice(0,500)
                .filter(a=>a.getClientRects().length && !a.hasAttribute('download'))
                .map(a=>[a.innerText.trim().slice(0,100),a.href])""")
            seen=set()
            for title,url in rows:
                if not title or url in seen or not url.startswith("https://"): continue
                try: site(url)
                except ValueError: continue
                seen.add(url)
                self.options.append((title,url))
                if len(self.options)==12: break
            return "\n".join(f"{i}. {title} • {urlsplit(url).hostname}" for i,(title,url) in enumerate(self.options,1)) or "No visible HTTPS links"
        if key=="follow":
            _,url=self.target(value)
            check()
            dest=context.new_page()
            result=inspect_page(dest,url)
            self.select(dest)
            return result
        if key=="readpage":
            return p.title()+"\n"+p.locator("body").inner_text(timeout=4000)[:8000]
        if key=="findtext":
            text=p.get_by_text(value,exact=False).first
            text.scroll_into_view_if_needed(timeout=4500)
            text.evaluate("""e=>{const frame=document.createElement('div'), r=e.getBoundingClientRect();
              Object.assign(frame.style,{position:'fixed',pointerEvents:'none',zIndex:'2147483647',
                left:r.x+'px',top:r.y+'px',width:r.width+'px',height:r.height+'px',
                outline:'3px solid #09d8ec',background:'#09d8ec33'});
              document.body.append(frame);setTimeout(()=>frame.remove(),1600)}""")
            p.wait_for_timeout(1400)
            return "Found • "+text.inner_text(timeout=2500)[:240]
        if key in ("up","down"):
            return p.evaluate("""dir => {const before=scrollY; window.scrollBy({top:dir*innerHeight*.75,behavior:'instant'});
                return before===scrollY?'Scroll limit reached':'Page position '+Math.round(scrollY)+' px'}""",1 if key=="down" else -1)
        video=p.locator("video:visible, audio:visible").first
        video.wait_for(state="visible",timeout=3500)
        if key=="play":
            video.evaluate("v=>{v.play().catch(()=>{})}")
            p.wait_for_timeout(600)
        else: video.evaluate("v=>v.pause()")
        if video.evaluate("v=>v.paused")!=(key=="pausemedia"):
            raise ValueError("Playback blocked. Use the player manually.")
        return "Playing" if key=="play" else "Media paused"

CARDS=[
 ("Which command shows inode usage?","df -i","du -sh","lsblk","Use inode counts when disk space is free but new files fail."),
 ("Which command checks a service without changing it?","systemctl status nginx","systemctl restart nginx","systemctl enable nginx","Status displays current state and recent logs."),
 ("Which command lists logical volumes?","lvs","vgs","pvs","pvs lists physical volumes and vgs lists volume groups."),
 ("Which command shows the current boot log?","journalctl -b","journalctl -b -1","uptime","The offset -1 selects the previous boot."),
 ("Which tool displays file ACLs?","getfacl","setfacl","umask","getfacl lists named entries and effective permissions."),
 ("Which command shows listening TCP sockets?","ss -ltn","ip route","ip link","The flags request listening TCP sockets with numeric addresses."),
 ("Which command displays active swap?","swapon --show","df -h","lsmod","The report includes source, size and use."),
 ("Which command shows the SELinux mode?","getenforce","getent","groups","The result can be Enforcing, Permissive or Disabled.")]
class Practice:
    def __init__(self):
        self.index=self.correct=0
        self.pending=False
        self.missed=[]
    def run(self,key,arg):
        if key=="score": return f"Score {self.correct}/{self.index}\nReview • "+(", ".join(self.missed) or "No misses")
        q,right,b,c,hint=CARDS[self.index%len(CARDS)]
        choices=[right,b,c]
        offset=(self.index*2+1)%3
        choices=choices[offset:]+choices[:offset]
        if key=="quiz":
            self.pending=True
            return q+"\n"+"\n".join(f"{letter}. {item}" for letter,item in zip("ABC",choices))+"\nUse answer A, B or C"
        if not self.pending or arg.upper() not in ("A","B","C"): raise ValueError("Start quiz, then answer A, B or C")
        good=choices["ABC".index(arg.upper())]==right
        self.pending=False
        self.index+=1
        self.correct+=int(good)
        if not good: self.missed.append(right)
        return ("Correct" if good else "Review")+" • "+right+"\n"+hint+f"\nScore {self.correct}/{self.index} • quiz for next"

def readiness():
    from importlib.util import find_spec
    import os
    import shutil
    from pathlib import Path
    import socket
    model=os.getenv("MARKX_WHISPER","")
    checks={"Web automation package":bool(find_spec("playwright")),
            "Microphone dependencies":all(find_spec(m) for m in ("sounddevice","faster_whisper")),
            "Offline speech folder":bool(model and Path(model).is_dir()),
            "Voice output package":bool(find_spec("pyttsx3")),
            "Gesture packages":all(find_spec(m) for m in ("cv2","mediapipe")),
            "OCR engine":bool(shutil.which("tesseract")),
            "GPU command":bool(shutil.which("nvidia-smi")),
            "Git command":bool(shutil.which("git"))}
    try:
        with socket.create_connection(("127.0.0.1",11434),timeout=.5):
            checks["Local chat port"]=True
    except OSError: checks["Local chat port"]=False
    return "\n".join(("✓ Found   " if ok else "– Missing   ")+label for label,ok in checks.items())
