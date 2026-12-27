# Anubhav (அனுபவ்)

**Learn from the shop that closed, before you open yours.**

Anubhav is an AI co-founder for first-time founders in Salem, Tamil Nadu. It collects what small shop owners learned, including those who had to close, and turns it into a plan a new founder can act on. It works by voice or text, in Tamil and English, and its AI runs on an ordinary laptop with no internet and no API key.

Built for the GHCI 27 Hackathon, Problem Statement 1: *Founder's Edge: GenAI for Equitable Entrepreneurship*.

> **What is real and what is not.** This is a working prototype. All 112 owner stories are invented for the demo, and the starting figures for the newer businesses are rough planning figures, not survey data. The map places are real (OpenStreetMap). Replace the stories with consented interviews before anyone relies on the advice.

## What it does

1. **Talk.** Ask anything in Tamil or English. Business figures come from the app's own checked calculations; open questions are answered by a small generative AI on the same computer.
2. **Check an idea.** Similar shops nearby, why some closed, and how many sales a day cover the rent.
3. **Choose a place.** Ten areas of Salem scored for that business, with a side-by-side comparison.
4. **Arrange money and papers.** Matching schemes, a draft project report, a registration sheet and bank-interview practice.
5. **Keep accounts.** Simple daily records that grow into a loan file.
6. **Share a story.** An owner tells their story in their own words. The AI turns it into facts, asks about doubtful figures, and a person approves it before others see it.

It covers 47 businesses, and any other business can be typed in.

## How generative AI is used

The app needs no cloud AI. The writing model is **Google Gemma 4 E2B** (Apache-2.0, 4-bit), run by **llama.cpp**.

| Job | What the AI does | How it is kept honest |
|---|---|---|
| Read a spoken story | Turns loose Tamil, English or mixed speech into facts | A fact is kept only if its exact words are in the story and the number is in those words. A figure read in two ways is put back to the owner. |
| Explain simply | Explains the advice in easy words, using the owners' stories (retrieval-augmented generation) | Code removes any sentence with a figure that is not in the advice or the stories |
| Answer anything | Replies to questions the app has no checked answer for | Labelled as an AI answer. Rupee and percentage figures it was not given are removed. |

A second, smaller model (**multilingual-e5-small**, MIT) understands what is being asked and chooses the topic. It never writes text.

### Measured results

| Check | Result |
|---|---|
| Facts found in 10 loosely worded stories, rules alone | 33 of 81 (41%), 92% of kept facts right |
| Same stories, rules + generative AI | **69 of 81 (85%)**, 93% of kept facts right |
| Topic of 79 unseen questions | 59% right first, 89% in the top three |

The stories and questions were written by the developer and are few, so these show direction and are not a research result. Repeat them with `eval/run_ai_reader.py` and `eval/run_questions.py`.

## Architecture

```mermaid
flowchart LR
  U[Founder or shop owner<br/>voice or text, Tamil / English] --> W[Website<br/>React + Vite]
  W --> S[Server<br/>Flask + Waitress]
  S --> Q[Understand the question<br/>multilingual-e5-small]
  Q -->|known topic| R[Checked answers<br/>break-even, area scores, schemes]
  Q -->|open question| G[Generative AI<br/>Gemma 4 E2B on llama.cpp]
  S -->|told story| G
  R -->|explain simply| G
  G --> C[Checks in code<br/>quoted words, figures]
  C --> P[Person approves a story]
  P --> D[(SQLite<br/>stories, accounts, ledger)]
  D --> R
  M[OpenStreetMap places] --> R
```

| Part | Built with |
|---|---|
| Website | React 19, React Router, Motion, Lucide icons, Vite, browser speech recognition |
| Server | Python 3.11, Flask, Waitress, SQLite |
| AI | Gemma 4 E2B (Q4_0) on llama.cpp b13721; multilingual-e5-small on ONNX Runtime with a scikit-learn classifier |
| Optional | Claude API, WhatsApp Cloud API (tested with simulated messages only) |

## Run it

Needs Python 3.11 or newer, Node 22 or newer, about 4 GB of disk and 3 GB of free memory.

```powershell
git clone https://github.com/vasantha93/anubhav.git
cd anubhav
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python scripts\get_ai.py
cd site; npm install; npm run build; cd ..
.venv\Scripts\python run.py
```

Open http://localhost:5050 in Chrome or Edge (voice typing needs one of them, and Chrome sends speech to Google to turn it into text). The AI needs about half a minute to load after the start.

- To save the 3 GB download, run `scripts\get_ai.py --small`. Everything works except the writing AI; the closest ready questions are offered instead.
- To switch the writing AI off, set `ANUBHAV_LOCAL_AI=0`.
- On Linux, use `.venv/bin/python` and forward slashes. For a server there is a `Dockerfile` (port 7860). It has not been tried on a server yet.

### A quick tour

1. Open the site, choose **Start your journey**, and make an account or continue as a guest.
2. Say or type `tiffin`, an area and your savings. Ask `How much should I sell daily?`, then tap **Explain simply**.
3. Ask something unusual, like `my first customer was rude, what do I do`.
4. **Places**: tick two areas and press **Compare**.
5. **Share a story**: press **Fill in a sample**. The misheard ₹40,000 rent is questioned before it is saved. Send it, then approve it in the **Team desk**.
6. In Talk, type `load practice days` to see 60 days of accounts and a sample loan file.

## Data

| Data | Source |
|---|---|
| Owner stories (112) | **Invented** by `data/make_demo.py` and `data/more_stories.txt` |
| Business figures (47) | Rough planning figures in `data/make_businesses.py` |
| Places in ten areas | © OpenStreetMap contributors, ODbL (`scripts/fetch_osm.py`) |
| Schemes | Government web sources, checked on 22 December 2026; confirm with the bank or District Industries Centre |
| Question topics (56) | Written for this app, `data/topics.txt` |

A story is cleaned of phone numbers, read by rules and then by the AI, checked against its own words and usual ranges, confirmed by the owner, and approved by a person.

## Privacy, safety and responsible AI

- Questions and stories are processed on the computer that runs the app. Nothing is sent to an AI company unless the optional Claude setting is turned on.
- Mobile numbers are stored as a keyed hash plus the last two digits. Passwords and recovery codes are hashed with scrypt. Numbers are **not verified**, because there is no SMS service.
- Six wrong tries lock a number for 15 minutes. Anyone can delete their data by typing `delete my data`.
- Every AI answer is labelled, and the app says when it has no stories or is unsure.
- A message about ending one's life never goes to the AI. It gets a fixed reply with Tele-MANAS 14416 and 112.
- Unlawful businesses are refused.

## Known limits

- Gemma 4 E2B is a small model. It can be wrong, its Tamil is weaker than its English, and it does not know today's news or prices.
- On a laptop with no separate graphics card, an answer usually takes 10 to 30 seconds and reading a story up to a minute.
- Only Salem has area scores. WhatsApp voice notes, mentor calls and sending government forms are not built.
- The Tamil text should be read by a native speaker before a pilot.

## Growing it

The town, businesses, topics and stories are data files, so a new town needs new stories and a map download, not new code. Each new consented story improves the advice for the next founder. The AI runs on the partner's own computer, so there is no cost per question.

## Where things are

| Place | Does |
|---|---|
| `anubhav/local_ai.py` | The generative AI: prompts, running the model, checks |
| `anubhav/understand.py` | Finds the topic of a question |
| `anubhav/bot.py`, `answers.py` | The conversation |
| `anubhav/extract.py`, `claude_layer.py` | Story to record, number checks, optional Claude |
| `anubhav/advice.py`, `ledger.py` | Evidence, break-even, area scores, schemes, accounts |
| `anubhav/server.py`, `auth.py`, `store.py` | Pages and API, accounts, database |
| `site/src/` | Website source; colours in `styles/base.css`, layout in `styles/calm.css` |
| `tests/`, `eval/` | Automatic tests and measurements |

```powershell
.venv\Scripts\python -m pytest -q
```

Before putting it online, serve it over HTTPS and set `ANUBHAV_SECRET` and `ANUBHAV_DESK_KEY`. `python manage.py make-team <number>` opens the team desk to an account. Back up `data/anubhav.key` with the database: without it nobody can log in.

To use Claude instead of the local model for open questions and stories: `ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart`, then `ANUBHAV_USE_CLAUDE=1`. It is billed per use and has not been tried live.

Third-party parts keep their own licences: Gemma 4 (Apache-2.0), llama.cpp (MIT), multilingual-e5-small (MIT), OpenStreetMap data (ODbL).
