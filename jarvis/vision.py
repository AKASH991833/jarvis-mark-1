"""Opt-in local OCR and desktop guidance. No screenshot files."""
import os
import time

def assist(kind, value, check):
    if kind=="monitor":
        if os.name!="nt": raise ValueError("Windows only")
        import pyautogui
        check()
        pyautogui.hotkey("win","shift","right")
        return "Sent the move-window shortcut"
    from PIL import ImageGrab
    import pytesseract
    time.sleep(1)
    check()
    image=ImageGrab.grab()
    if kind=="screen": return pytesseract.image_to_string(image,timeout=12)[:3500] or "No text detected"
    data=pytesseract.image_to_data(image,output_type=pytesseract.Output.DICT,timeout=12)
    for i,text in enumerate(data["text"]):
        if text and value.casefold()==text.casefold():
            import tkinter as tk
            check()
            x,y,w,h=(data[key][i] for key in ("left","top","width","height"))
            root=tk.Tk()
            root.overrideredirect(True)
            root.geometry(f"{w+16}x{h+16}+{max(0,x-8)}+{max(0,y-8)}")
            root.configure(bg="#16eacf")
            root.attributes("-topmost",True)
            root.attributes("-alpha",.42)
            root.after(2600,root.destroy)
            root.mainloop()
            return f"Highlighted {text} at {x}, {y}"
    raise ValueError("No exact word match on primary screen")
