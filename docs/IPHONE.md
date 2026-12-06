# Jarvis on iPhone: step by step

**How it works:** your iPhone Shortcut sends what you say to Jarvis running on your Mac. Jarvis
answers, and the iPhone speaks the answer and opens YouTube, an app, or a call.
**The Mac must be on, awake, and running Jarvis**, and at first on the **same Wi-Fi** as the iPhone.

Total time: about 15 minutes.

---

## Part 1: Start Jarvis on the Mac (5 min)

1. Get a free Gemini API key: open **aistudio.google.com**, sign in, then **Get API key → Create API key**. Copy it.
2. Get this project onto the Mac: on GitHub open the repo, switch to the branch
   `claude/modest-rubin-jhtdve`, then **Code → Download ZIP**, and unzip it.
3. In the unzipped folder, **double-click `start-jarvis-for-iphone.command`**.
   - If macOS says it can't be opened: **right-click it → Open → Open**.
   - If it says "permission denied", open Terminal and run: `chmod +x ` (with a space), drag the file into
     the window, press Enter, then double-click again.
4. When asked, paste your Gemini key and press Enter. (You only do this once.)
5. If macOS asks **"Allow Python to accept incoming connections?"**, click **Allow**.
6. The Terminal window shows something like:
   ```
   URL:    http://192.168.1.20:8765/command
   Token:  AbC123...
   Test in iPhone Safari first:  http://192.168.1.20:8765/
   ```
   **Keep this window open.** Closing it stops Jarvis.

## Part 2: Test the connection from the iPhone (2 min)

1. On the iPhone, open **Safari** and go to the **"Test in iPhone Safari"** address from the Mac.
2. The **Jarvis connection test** page should load. If it doesn't, see *Problems* below.
3. Type the **Token** from the Mac, type `play lofi music on YouTube`, and tap **Send to Jarvis**.
4. You should see a reply and "Would open: https://www.youtube.com/…". **Now the brain works.**

## Part 3: Build the Shortcut (8 min)

Open the **Shortcuts** app, tap **+** (top right), and add these actions in order. Use the search bar at the bottom
("Search for apps and actions") to find each one.

| # | Search for | Set it up like this |
|---|---|---|
| 1 | **Dictate Text** | Leave the defaults. Language: yours. Stop Listening: *After Pause*. |
| 2 | **Get Contents of URL** | Tap the URL and paste the **URL** from the Mac (`http://…:8765/command`). Tap **▸ Show More**: **Method** → `POST`. **Headers** → *Add new header*: Key `X-Jarvis-Token`, Value = your **Token**. **Request Body** → `JSON` → *Add new field* → **Text**: Key `text`, Value: tap it and choose the magic variable **Dictated Text**. |
| 3 | **Get Dictionary Value** | Make it read: *Get **Value** for **reply** in **Contents of URL***. |
| 4 | **Speak Text** | It should say *Speak **Dictionary Value***. |
| 5 | **Get Dictionary Value** | *Get **Value** for **open_url** in **Contents of URL*** (tap the input and pick *Contents of URL* again, not the previous Dictionary Value). |
| 6 | **If** | *If **Dictionary Value** **has any value***. |
| 7 | **Open URLs** | Drag it **inside** the If (between *If* and *Otherwise*). Input: **Dictionary Value**. |

Finally, tap the name at the top, **Rename** it to **Jarvis**, and tap **Done**.
The first time it runs, iOS asks to allow Jarvis to connect to the Mac address and the local network. Tap **Allow**.

## Part 4: Use it

- **Hands-free:** say **"Hey Siri, Jarvis"**. When it starts listening, say for example:
  - "Play Arijit Singh songs on YouTube"
  - "Open Instagram"
  - "Call Mom". First add numbers on the Mac in `~/.jarvis/contacts.json`, e.g. `{"mom": "+9779800000000"}`. iPhone will ask you to tap **Call**.
  - "Remember that my favourite music is Nepali lok geet"
  - "No, that's wrong, I meant …". It saves the correction as a lesson.
- **One tap:** add the Shortcut to your Home Screen (in the shortcut: **Share → Add to Home Screen**) or to the
  **Action Button** (iPhone 15 Pro and later: Settings → Action Button → Shortcut → Jarvis).
- **From the Lock Screen:** Settings → Siri → *Allow Siri When Locked* must be on.

If Siri doesn't start dictating when you say "Hey Siri, Jarvis", replace action 1 with **Ask for Input**
(Input Type *Text*, Prompt "What do you need?"). Siri reads the prompt aloud and listens for your answer.

## Using it away from home Wi-Fi

Install **Tailscale** (free) on the Mac and the iPhone and sign in with the same account on both. In the
Tailscale app on the Mac, copy its `100.x.x.x` address and use `http://100.x.x.x:8765/command` as the
Shortcut URL. Traffic between your devices is encrypted. **Do not** open port 8765 on your router.

## Problems

| What you see | Fix |
|---|---|
| Safari test page doesn't load | Same Wi-Fi on both? Mac Terminal window still open? Allowed Python in the macOS firewall (System Settings → Network → Firewall → Options)? |
| "Wrong token" / 401 | Copy the token again from the Mac window. It's also saved in `~/.jarvis/token`. |
| "Sorry, my brain is offline" | Gemini key is wrong or has no quota. Delete `~/.jarvis/gemini_key` and restart to enter it again. |
| Siri says "There was a problem with the app" | Usually the Mac is asleep or Jarvis was closed. Restart the `.command` file. |
| Mac's address changed | Wi-Fi addresses can change after a router restart. Check the Mac window and update the Shortcut URL (or use Tailscale, whose address doesn't change). |
