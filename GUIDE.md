# The Daily Brief: Step-by-Step Guide

This guide assumes you have never done this before. Follow the parts in order. Each command goes in a **terminal**: the black window where you type commands. Type the command and press **Enter**.

- **Part 1–4:** make your first newspaper on your own computer (about 30 minutes)
- **Part 5:** personalise it
- **Part 6:** print it double-sided
- **Part 7–8:** automate it with GitHub and have it emailed to you every morning
- **Part 9–10:** daily routine and fixing problems

---

## Part 1: Install the tools (one time)

### 1.1 Python

**Windows**
1. Go to <https://www.python.org/downloads/> and download Python 3.12 or newer.
2. Run the installer. **Tick "Add python.exe to PATH"** at the bottom of the first screen, then click *Install Now*.
3. Open the Start menu, type `cmd`, and open **Command Prompt**. Type:
   ```
   python --version
   ```
   You should see `Python 3.12.x` or newer.

**Mac**
1. Download Python from <https://www.python.org/downloads/> and run the installer.
2. Open **Terminal** (press Cmd + Space and type "Terminal"). Type:
   ```
   python3 --version
   ```
   On a Mac, type `python3` wherever this guide says `python`.

### 1.2 Google Chrome (recommended)
The project prints the PDF with a hidden browser. It downloads its own browser in Part 3, but if that ever fails it falls back to Chrome or Edge.

### 1.3 A text editor (recommended)
Install **Visual Studio Code** (<https://code.visualstudio.com/>), which is free. You will use it to edit the settings files. Notepad works too.

---

## Part 2: Put the project on your computer

1. Download `the-daily-brief.zip`.
2. Right-click it and choose **Extract All** (Windows) or double-click it (Mac).
3. Move the extracted `the-daily-brief` folder somewhere simple, for example `Documents`.
4. Open a terminal **inside that folder**:
   - **Windows:** open the folder in File Explorer, click the address bar, type `cmd` and press Enter.
   - **Mac:** right-click the folder in Finder and choose **New Terminal at Folder**. If you don't see it, open Terminal and type `cd ` (with a space), drag the folder into the window, and press Enter.

To check, type `dir` (Windows) or `ls` (Mac). You should see `README.md`, `GUIDE.md`, `daily_brief` and so on.

---

## Part 3: Set up the project (one time)

Type these commands one at a time.

**1. Create a private Python environment.** This keeps the project's packages separate from the rest of your computer:
```
python -m venv .venv
```

**2. Switch it on.** Do this every time you open a new terminal for this project:
- Windows: `.venv\Scripts\activate`
- Mac: `source .venv/bin/activate`

You will see `(.venv)` at the start of the line.

**3. Install the packages:**
```
pip install -r requirements.txt
```

**4. Install the browser used to make the PDF** (about 150 MB):
```
python -m playwright install chromium
```

**5. Create your personal settings files:**
```
python -m daily_brief init
```
This makes `config.json`, `habits.json`, `news_sources.json` and `.env`. They are private: Git is told never to upload them.

**6. Check everything:**
```
python -m daily_brief check
```
You should see `✓ Settings are valid.` and a summary of your newspaper.

**7. Run the automatic tests** (optional, takes about 30 seconds):
```
python -m pytest
```
All tests should pass.

---

## Part 4: Make your first newspaper

**Demo edition.** This works offline and uses clearly marked sample news:
```
python -m daily_brief build --demo
```

**Real edition.** This needs internet:
```
python -m daily_brief build
```

You will see something like:
```
Stories: world 4, Pakistan 3, tech 3
✓ Newspaper ready: .../output/daily-brief-2026-12-07.pdf
```

Open the `output` folder and double-click the PDF. `output/preview/` has a picture of each page.

**Check your news feeds:**
```
python -m daily_brief sources
```
Each feed shows ✓ with a story count, or ✗ with the reason it failed. Sites sometimes change their feed addresses. If one keeps failing, set `"enabled": false` for it in `news_sources.json`.

**Gold and silver prices** come from the Sarafa rates that Business Recorder publishes each day. The date of the rates is always printed next to them. The Sarafa associations announce rates during the day, so an early-morning edition usually shows **the previous day's closing rates, labelled "latest published; today's not yet announced"**. If the source page can't be read, or its rates are older than `prices.max_age_days` (default 1 day), the paper prints *unavailable* rather than guessing.

---

## Part 5: Personalise it

Open the project folder in VS Code (File → Open Folder). Edit only the files **without** `.example` in their name. After each change, run `python -m daily_brief check`. If you make a mistake, such as a missing comma, it tells you the line and column.

### Habits (`habits.json`)
```json
{
  "heading": "My Daily Habit Tracker",
  "max_items": 10,
  "habits": [
    {"name": "Wake up", "enabled": true},
    {"name": "Tahajjud", "enabled": true}
  ]
}
```
- **Rename** a habit: change its `"name"`.
- **Add** a habit: copy a line. Every line except the last ends with a comma.
- **Remove** a habit: delete its line, or set `"enabled": false` to hide it for now.
- **Reorder:** move the lines. They print in this order.
- **Heading** and **how many** show: change `"heading"` and `"max_items"`.

### Main settings (`config.json`)
| Setting | Example | Meaning |
|---|---|---|
| `location.city`, `timezone`, `latitude`, `longitude` | Islamabad, Asia/Karachi, 33.68, 73.05 | Date, weather and printed city |
| `currency.code` | PKR | Currency label |
| `news.stories_per_section` | world 4, pakistan 3, technology 3 | Maximum stories (fewer are used if space is short) |
| `news.priority_topics` | "seed law", "IMF" … | Stories mentioning these rank higher |
| `news.max_age_hours` | 24 | Preferred news age |
| `sections` | `"enabled": false` | Switch a section off |
| `quran.avoid_repeat_days` | 365 | No verse repeats within this many days (or until all have been used) |
| `appearance` | fonts, colours, `body_font_size_pt`, `min_font_size_pt` | Look of the paper. Keep the minimum at 7.5 or above for readability |
| `prices.max_age_days` | 1 | How old the latest published rates may be before they are hidden |
| `delivery.method` | `local`, `email` or `telegram` | Where the PDF goes |
| `schedule.generate_time_local` | 05:30 | Your preferred time (see Part 8.6) |
| `ai_summary.enabled` | false | Optional AI explanations (see Part 8.7) |

You only need to keep the settings you change. Anything you delete falls back to the example value.

### News sources (`news_sources.json`)
Each source has a `name`, `publisher`, `url` (an RSS feed), `category` (`world`, `pakistan` or `technology`), `kind` (`news`, `official`, `research` or `analysis`) and `enabled`. To add a feed, copy a block and change it. Then test it with `python -m daily_brief sources`.

### Quran verses (`daily_brief/resources/quran/verses.json`)
There are 31 carefully prepared verses. To add one, copy an entry and give its `surah` and `ayah` numbers. The Arabic and Urdu text are filled in automatically from the verified dataset. Write the root notes, reflection and lesson yourself, and check root meanings in a lexicon (Mufradat al-Quran by Raghib Isfahani, Lisan al-Arab, Lane's Lexicon) before adding them. `python -m pytest` checks that every entry is complete.

### Gardening (`daily_brief/resources/gardening_islamabad.json`)
Month-by-month sowing, transplanting and weekly tasks. Edit them to match your own garden.

---

## Part 6: Print it double-sided

The PDF has exactly 2 pages, so it fits **one A4 sheet**, front and back.

**Windows (Edge, Chrome or Acrobat Reader)**
1. Open the PDF and press **Ctrl + P**.
2. Paper size: **A4**. Scale: **Actual size / 100%** (not "Fit", which shrinks the margins).
3. Double-sided: **Print on both sides → Flip on long edge**.
4. If your printer can't print both sides automatically, choose **Print on both sides manually**. Windows prints page 1, then tells you to turn the paper over.

**Mac (Preview)**
1. Open the PDF and press **Cmd + P**, then click **Show Details**.
2. Paper size: **A4**. Scale: **100%**.
3. Tick **Two-Sided** and choose **Long-Edge binding**.

**Printing manually, one page at a time:** print page 1 only. Put the sheet back in the tray printed side up or down, depending on your printer (try once with a scrap sheet and mark the top edge). Then print page 2.

**From your phone:** open the PDF from the email (or Telegram), tap Share → Print, choose A4 and double-sided (long edge).

**Tips:** the paper is designed in black and white, so "Grayscale" saves ink. Standard 80 g/m² paper works. 100 g/m² looks nicer and keeps ink from showing through.

---

## Part 7: Get the newspaper by email (recommended)

Email is free, works on any phone, and needs no extra app. These steps use Gmail; other providers work too (see the end of 7A).

### 7A. Email with Gmail

**Step 1: Turn on 2-Step Verification.** Google only allows app passwords when this is on.
1. Open <https://myaccount.google.com/security> and sign in.
2. Under "How you sign in to Google", click **2-Step Verification** and follow the steps (usually a code sent by SMS).

**Step 2: Create an app password.** This is a separate 16-letter password just for this project, so your real password is never used.
1. Open <https://myaccount.google.com/apppasswords>.
2. Type a name such as `Daily Brief` and click **Create**.
3. Google shows a password like `abcd efgh ijkl mnop`. Copy it now; Google won't show it again. (If you lose it, delete it and create a new one.)

If that page says app passwords are unavailable, 2-Step Verification is not on yet, or the account is a work/school account that doesn't allow them.

**Step 3: Test it on your computer.**
1. Open `.env` in VS Code and fill in:
   ```
   EMAIL_ADDRESS=yourname@gmail.com
   EMAIL_APP_PASSWORD=abcd efgh ijkl mnop
   EMAIL_TO=yourname@gmail.com
   ```
   `EMAIL_TO` is who receives it. Leave it empty to send to yourself, or list several addresses separated by commas.
2. Run:
   ```
   python -m daily_brief build --demo
   python -m daily_brief send --by email
   ```
   Within a minute an email titled "THE DAILY BRIEF" arrives with the PDF attached. Check the Spam folder the first time, and mark it "Not spam".
3. To email it automatically after every build on your computer, set `"method": "email"` under `"delivery"` in `config.json`.

**Not using Gmail?** Add `SMTP_HOST` and `SMTP_PORT` to `.env` with your provider's values, for example Outlook: `smtp.office365.com` and `587`.

### 7B. Telegram (optional alternative)

**Create a bot:**
1. In Telegram, search for **@BotFather** (the official one, with a blue tick) and press Start.
2. Send `/newbot`, choose a name (for example "My Daily Brief") and a username ending in `bot`.
3. BotFather replies with a **token** like `123456789:ABCdef…`. Keep it secret, like a password.

**Find your chat ID:**
1. Open your new bot in Telegram and send it any message, such as "hi".
2. In your web browser, open this address, putting your token in place of `<TOKEN>`:
   `https://api.telegram.org/bot<TOKEN>/getUpdates`
3. Find `"chat":{"id":` followed by a number, for example `987654321`. That is your chat ID.

**Test it on your computer:**
1. Open `.env` and fill in the two lines:
   ```
   TELEGRAM_BOT_TOKEN=123456789:ABCdef...
   TELEGRAM_CHAT_ID=987654321
   ```
2. Run:
   ```
   python -m daily_brief build --demo
   python -m daily_brief send --by telegram
   ```
   The PDF should arrive in Telegram.
3. To send it automatically after every build, set `"method": "telegram"` under `"delivery"` in `config.json`.

---

## Part 8: Automate it with GitHub (free)

GitHub Actions runs the project on GitHub's computers every morning, so your computer can stay off.

### 8.1 Create an account
Sign up at <https://github.com>. The free plan is enough.

### 8.2 Create the repository
1. Click **+** (top right) → **New repository**.
2. Name: `the-daily-brief`.
3. Choose **Public** to share it with others; your personal settings stay secret (see 8.4). Choose **Private** if you prefer.
4. Don't tick "Add a README" (the project already has one). Click **Create repository**.

### 8.3 Upload the project
The easiest way is **GitHub Desktop** (<https://desktop.github.com/>):
1. Install it and sign in.
2. File → **Add local repository** → choose your `the-daily-brief` folder. When it says it is not a Git repository, click **create a repository**, then **Create repository**.
3. Check the list of files on the left. It must **not** contain `config.json`, `habits.json`, `news_sources.json`, `.env`, `.venv`, `output` or `data`. The included `.gitignore` hides them automatically.
4. Type a summary such as "First version" and click **Commit to main**.
5. Click **Publish repository**. Use the name `the-daily-brief`, set the privacy you chose, and publish.

<details><summary>Or with Git commands (if you have Git installed)</summary>

```
git init
git add .
git status            # make sure config.json, habits.json and .env are NOT listed
git commit -m "First version"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/the-daily-brief.git
git push -u origin main
```
</details>

> Uploading through the GitHub website also works, but the `.github` folder (which holds the automation) is hidden on Macs and easy to miss. GitHub Desktop avoids this.

### 8.4 Add your private settings as secrets
On GitHub, open your repository → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**. Add each of these. Nobody can read a secret after it is saved, not even in a public repository.

| Secret name | What to paste | Needed? |
|---|---|---|
| `HABITS_JSON` | The whole content of your `habits.json` | Recommended |
| `CONFIG_JSON` | The whole content of your `config.json` | If you changed it |
| `NEWS_SOURCES_JSON` | The whole content of your `news_sources.json` | If you changed it |
| `EMAIL_ADDRESS` | Your Gmail address | For email |
| `EMAIL_APP_PASSWORD` | The 16-letter app password from Part 7A | For email |
| `EMAIL_TO` | Who receives it (optional; default is yourself) | Optional |
| `TELEGRAM_BOT_TOKEN` | Your bot token | For Telegram |
| `TELEGRAM_CHAT_ID` | Your chat ID | For Telegram |

If `EMAIL_APP_PASSWORD` exists, the workflow emails the paper automatically. If not, but the Telegram secrets exist, it uses Telegram. You don't need to change `config.json` for either.

### 8.5 Run it once by hand
1. Open the **Actions** tab. If asked, click **I understand my workflows, go ahead and enable them**.
2. Click **Daily newspaper** on the left → **Run workflow** → **Run workflow**.
3. Wait about 3–5 minutes for a green tick.
4. Open the run. Under **Artifacts**, download `daily-brief`: it holds the PDF and page previews. If you set up email (or Telegram), the PDF also arrives there.

A red ✗ means a step failed. Click it to read the message; Part 10 explains the common ones.

### 8.6 Choose the time
GitHub uses UTC time. Pakistan is UTC+5, so 05:30 in Islamabad is 00:30 UTC. That is already set:
```yaml
    - cron: "30 0 * * *"
```
For another time, change `schedule.generate_time_local` in `config.json` and run `python -m daily_brief cron`. It prints the exact line to paste into `.github/workflows/daily.yml`. Commit and push the change.

Notes:
- GitHub sometimes starts scheduled runs 5–30 minutes late.
- In **public** repositories, GitHub pauses schedules after 60 days with no new commits. It emails you first. Open the Actions tab and click **Enable workflow** to resume.

### 8.7 Optional: AI explanations
For policy stories, the paper can add *Who*, *Aim*, *For ordinary people* and *Benefits / risks*. The AI is told to use only the facts in the news summary. To turn it on:
1. Get a free API key from any OpenAI-compatible service. The default is Groq's free tier (<https://console.groq.com>). A local Ollama server also works.
2. Add the secret `AI_API_KEY` on GitHub, or put it in `.env` on your computer. Optionally set `AI_BASE_URL` and `AI_MODEL`.
3. In `config.json`, set `"ai_summary": {"enabled": true, "provider": "openai-compatible"}`.

If the AI service fails, the paper simply uses the normal summaries.

### 8.8 Is it really free?
- **Public repository:** GitHub Actions minutes are free and unlimited.
- **Private repository:** 2,000 free minutes a month. One run takes about 4 minutes, roughly 120 minutes a month.
- Gmail (up to 500 emails a day), Telegram bots, RSS feeds, Open-Meteo and the price page are free.
- Optional AI services have free tiers with daily limits.

---

## Part 9: Your daily routine

- **Automatic:** at about 05:30 the PDF arrives in your email. Open it and print it double-sided (Part 6).
- **On your computer instead:** open the terminal in the project folder, switch on the environment (Part 3, step 2) and run `python -m daily_brief build`.
- Tick the habit boxes with a pen, and use the three lines under the journal prompt.

---

## Part 10: Fixing problems

| Message | What to do |
|---|---|
| `'python' is not recognized` | Reinstall Python and tick **Add to PATH**. On a Mac, use `python3`. |
| `No module named …` | Switch on the environment (`.venv\Scripts\activate` or `source .venv/bin/activate`), then run `pip install -r requirements.txt` again. |
| `No browser found` / `Executable doesn't exist` | Run `python -m playwright install chromium`. |
| `… is not valid JSON (line 12, column 5)` | Look at that line in the settings file. Usually a comma is missing or there is one too many before `}` or `]`. |
| Feed shows ✗ in `sources` | The site may have changed its feed. Search the web for "<site> RSS", update the `url`, or set `"enabled": false`. |
| Prices show *unavailable* | The source page could not be read, or its newest rates are more than 1 day old. Open the link in `daily_brief/prices.py` to check. The paper never prints old prices as today's. |
| `PDF check failed` | Run `build` again. If it keeps failing, lower `stories_per_section` or switch a section off. The checks protect your printout. |
| Email: `Username and Password not accepted` | Use the 16-letter **app password** (Part 7A), not your normal Gmail password, and check `EMAIL_ADDRESS` is spelled correctly. |
| Email doesn't arrive | Look in Spam and mark it "Not spam". |
| Telegram: `chat not found` | Send your bot a message first, and check the chat ID. |
| GitHub run fails at "Write private settings" | A secret holds invalid JSON. Paste the whole file content again, including `{` and `}`. |
| Urdu or Arabic looks wrong | Make sure the `fonts` folder is present. It must be uploaded to GitHub too. |

Run `python -m daily_brief check` any time something seems off: it explains settings problems in plain words.

---

## A note on content

- Quranic Arabic and the Urdu translation are printed exactly as in the published dataset. Root notes and reflections are curated and labelled as linguistic or editorial, not tafsir. Please consult a scholar for rulings.
- News summaries come from the publishers' own feeds, with links. Labels such as *Proposed* or *Approved* are detected automatically and can be wrong, so open the link for important stories.
- Gardening dates suit Islamabad and Rawalpindi; adjust them for your own microclimate.
- Yoga poses are gentle, but stop if anything hurts, and ask a doctor if you have a medical condition.
