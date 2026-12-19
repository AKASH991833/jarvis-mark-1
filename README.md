# JARVIS • Mark X 5.0 alpha

A Windows-first personal workspace. This branch has two separate launchers. Mark X uses a local HTML dashboard controlled by Python and Playwright. Classic retains the earlier Tk assistant and cloud integrations. Their settings, features and privacy boundaries differ.

## Start on Windows

1. Install 64-bit Python 3.11 with Tk and extract the entire project into a writable folder.
2. Run `setup_markx.bat` once with internet access. This installs packages in .markx and downloads Chromium.
3. Double-click `run_markx.bat`. Keep the launcher running. Opening markx.html alone only displays the interface.
4. Try `health then processes`, then `diagnose`. In Assist, approve each external step in the dashboard. The default Web switch is off. Enable it for `search linux interview questions` or `research https://www.python.org`.

## Windows setup wizard

The Windows test job builds an unsigned Inno Setup installer from markx.iss and attaches it with a dashboard screenshot under Actions → tests → Artifacts. It installs Mark X for the current user, including Start menu shortcuts. Python 3.11 and internet access for the initial dependency download are still needed. Classic is only included in the source archive. The uninstaller leaves user data, .env and the local Python environment in place. Back up the vault before removing them.

## Studio in 5.0 alpha

Open **Studio** in the dashboard footer. Buttons marked … fill the command bar with a sample. Edit the selected text and press Enter.

| Workspace | Try these commands |
|---|---|
| Reading shelf | Use **Add file** or `index C:\Notes\Linux.pdf`, then `sources`, `lookup LVM`, `consult What is LVM?`, `unindex 1` |
| Encrypted planner | Unlock the vault in Settings. Try `todo Practice Linux`, `tasks`, `done 1`, `reopen 1`, `capture` (first 300 characters of the last result), `brief` |
| Reminders | `15 minute baad yaad dilana backup`, `agenda`, `dismiss 2` using the displayed ID |
| Focus | `timer 25`, `endtimer`, `timeline` |
| Local AI planning | `draft Check PC performance and storage`, then `startplan` for approval. Guide previews steps. Up to six built-in actions, no generated code. |
| Windows layout | `windows`, then `split 1 2` for two normal windows on the primary display. Use `unsplit` before locking. Windows with changed titles are skipped. |
| Storage | `disks`, `topfiles`, `duplicates` (compares file contents by SHA-256 in the top level of Downloads, no deletion) |
| Reports | **Inspect log** or `logcheck C:\Logs\app.log` counts error keywords in up to 2,000 recent lines / 512 KB. `export` writes the previous result in plain text to Documents/Jarvis reports. Check for sensitive data before exporting. |

The shelf holds excerpts of up to 12 documents in memory. Text inputs use up to 12,000 characters, PDFs up to 10 pages and spreadsheets up to 50 rows × 12 columns. Each excerpt is capped at 24,000 characters. Lookup ranks keywords. Consult sends up to five passages to local Ollama and lists their IDs. Verify answers against the originals. Draft also needs Ollama. Clear context removes the shelf, pending plan and activity list.

Reminders appear in the dashboard while running with the vault unlocked. Overdue reminders can appear again after unlocking a new session until dismissed. Focus timers are session-only. Locking clears the timer and saved window positions.

## New in 4.1

The dashboard now reserves its own command dock below the workspace. The center shows animated light filaments and a voice waveform that responds to mic levels. Use Ctrl+K for Quick actions. On small windows, panels stack vertically. The browser smoke test checks layout at five desktop sizes and captures the dashboard at 1536 × 864.

## New in 4.0

1. In Settings, choose whether the last work window should stay in front. Use Mini bar or Ctrl+Space on Windows to bring up the small command field. The global shortcut can conflict with an IME. The bar also has Pause, Resume, Take control and Stop.
2. Enable Web and try `YouTube pe Linux LVM search karo aur naye tab mein Canva kholo`. Jarvis types into the YouTube search field, checks the query and waits for a results renderer before continuing. A sign-in, consent page, changed layout or unavailable site can interrupt the task. The automated test uses intercepted pages and never signs in. The browser uses a separate profile.
3. On Windows try `windows`, then `focus 2`, `maximize 2`, `restore 2` or `minimize 2`. Check the title before allowing each step. Refresh the list after title changes.
4. Use `explain` to interpret the last result locally. Set MARKX_VISION_MODEL to an installed vision-capable Ollama model and use `look` for a single approved primary-screen capture. Hide sensitive windows before approval. The screenshot goes to the loopback model. Its description may appear in the dashboard and speech output. The model has no action tools. Regular screen OCR also supports follow-up questions.
5. Optional voice follow-ups accept local chat questions for 15 seconds after an answer. To run an action use the wake word again. Anyone near the mic may be heard. Toggle this off in shared spaces. Speech is phrase-based.
6. In Settings → Connections choose Gemini or Groq, enter the provider's text model ID and a matching key. Use Web and `cloud Explain swap memory` to review a single outgoing question. Only the question goes to that provider. No automatic fallback, tool calls or conversation history. Provider rates and quotas apply. Use Lock or Exit to drop the key. Lock also ends the vault session and clears chat context. Open browser tabs remain open.
7. Test lab contains 20 manual checks for the current device. Checking 19 including the three safety checks meets the device checklist target. It does not measure general intelligence or accuracy. Check only tasks actually verified with your hardware.

## New in 3.1

- Start with **Setup check** or `checkup` to check local components. A detected package or port is not a hardware test.
- Enable Web, then try `open https://www.python.org then links`. Use `follow 2` to open a numbered HTTPS link after checking its destination. Up to twelve links are listed. Refresh the list if the page changed. No form submission or account actions are automated.
- Use `tabs`, then `tab 1` to select a Mark X tab. Commands target the selected page, not whichever window happens to be in front. Try `findtext Documentation`, `down`, `up`, `play` or `pausemedia`. Playback depends on a visible HTML media element and browser permissions.
- Use `readpage` or `document PATH` followed by `highlights` for four locally ranked sentences. Ask `about Explain in Hindi` with local Ollama for questions about that snapshot. Read the page again after navigation. Clear context clears the text snapshot, local chat history, replay and retry. Tabs, saved vault notes and quiz results stay available.
- Hindi and Hinglish examples include `पेज पढ़ो`, `links dikhao`, `pehla link kholo`, `neeche karo`, `iska matlab`. Optional voice input accepts “Jarvis pause” and “Jarvis resume”.
- Start `quiz`, submit `answer C`, ask for `score`, then run `quiz` again. Eight Linux questions cycle with explanations and a review list kept for this session.
- Retry is available after selected read-only failures. It retries the failed step and remaining steps, checking permissions again. Starting a different plan clears the retry option. A stopped task is never automatically resumed.

## What works in Mark X

- Guide previews steps. Assist asks before external actions. Autopilot is limited to listed actions. Reading documents or screen text, moving files, scheduling and writing memory always require review. The Lock button blocks new actions. Lock or exit to end the vault session.
- Watch web tasks in a separate visible Chromium session. This is an isolated profile. Search opens results, it does not select or play a video. Page checks verify HTTP response and visible content, not relevance. Use the floating controls while a window opens. Take control cancels the remaining plan and leaves the window open. Keep Jarvis running while using its browser.
- Try `notepad kholo aur calculator kholo`, `files`, `linux lab`, `security mode`, `developer mode`, `lesson`, `system`. Commands stream in Live activity. Linux status lists WSL distributions on Windows. Git commands require a Git checkout and Git in PATH. Windows window detection may fail with localized titles or an existing instance.
- Press Esc in the dashboard or Ctrl+Alt+Esc on Windows to cancel. Stop is cooperative. An active browser call, model response or OS operation may finish. Stop does not undo completed actions. The global shortcut might conflict with Windows or other apps.
- Settings opens a passphrase-protected local vault in data/markx.enc. Use a unique passphrase of at least ten characters. No recovery service. Use one instance at a time. Try `learn topic = Linux`, `memory`, `forget topic`, `teach morning = health then processes`, `run morning`, `schedule 09:30 morning`, `schedules`. Local diagnostic schedules use the PC clock while the app is open, idle and unlocked. Forgetting a workflow removes its schedule. Replay repeats the last successful request.
- `organize` previews supported files in the home Downloads folder. It skips existing destinations. Requires a filesystem supporting hard links, e.g. NTFS. `undo` restores the last batch if paths are unchanged. Undo before sorting again. Keep backups. The journal cannot protect against a crash during a move.
- `document C:\Users\Akash\Documents\notes.pdf` extracts up to ten PDF pages. DOCX paragraphs, first 50 rows of the active Excel sheet, TXT, CSV and logs are also supported. Only use trusted files. Text is limited to 10,000 characters.
- Optional local Ollama listening at 127.0.0.1:11434 with model llama3.2:3b or MARKX_MODEL in .env enables `ask Explain swap`, `summary` of the last output and `translate to Hindi: Good morning`. Chat remembers four turns in RAM. Model output cannot trigger actions. Unlocked notes are included in local ask prompts. Close the app to clear previous turns.
- Voice output uses the installed system voice. For local voice input and gestures run `.markx\Scripts\python.exe -m pip install -r requirements-sensors.txt` and point MARKX_WHISPER in .env at an existing faster-whisper model directory. Enable the mic and say “Jarvis health” or “Jarvis stop”. Voice is phrase based. Use headphones. Anyone near the mic can issue commands. Camera mode shows a local preview. Hold up four fingers to pause or close your fist to stop. Camera and mic are off on startup.
- For `screen` and `guide Settings`, install Tesseract in PATH. Switch to the target window immediately after approval. The first exact word match on the primary display is highlighted. `monitor` sends the Windows move-to-next-screen shortcut to the foreground window.
- The web switch gates new network actions and cloud chat. Existing pages can keep loading. Clear context leaves saved vault entries intact. Pattern masking is best effort. Do not expose passwords or OTPs. Close the app to clear the session. Never use untrusted browser or model executables.

## Verification and scope

Run `python -m unittest discover -s tests -v` with dependencies installed. Set MARKX_UI_TEST=1 for the Playwright dashboard test. Verify mic, gestures, overlays, window matching, multi-monitor scaling and shortcuts on real Windows hardware before relying on them.

This alpha does not integrate every Classic tool into Mark X. No general-purpose autonomous desktop agent, arbitrary remote shell, dedicated mobile client or full-duplex conversation yet. Mark X supports a restricted Telegram control channel.

## Classic compatibility

Classic uses install.bat and run.bat. It can interact with cloud services and stores some history locally in plain text. The old WhatsApp automation is now draft-first with manual send. Automatic code changes, self-update and unreviewed plugins are disabled by default. Clipboard collection requires CLIPBOARD_HISTORY=true. Classic is a separate experimental assistant. Do not give it administrator privileges.

## Optional integrations

- With Web enabled, use `compare https://www.python.org https://docs.python.org` for a local Ollama comparison of 2–4 visible source pages. Review the linked pages for accuracy.
- `graphics` queries NVIDIA GPU temperature and utilization when nvidia-smi is available.
- `server` requires Web, approval, OpenSSH, an authorized MARKX_SSH_HOST, a verified known_hosts entry and key authentication. Only uptime and root filesystem usage are requested.
- Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID for a dedicated private chat in .env. Enable Web and the phone checkbox in Settings. Only fresh /pause, /take and /stop messages from that private account are accepted. This uses Telegram polling and does not send PC data to the chat. Do not run Classic on the same bot concurrently.
