
# Hook Agent

Turn real advertising research into better hooks, with AI and human approval.

Hook Agent studies real coach advertisements, identifies the patterns behind effective hooks, and generates new hooks for a sample coaching offer.

Instead of accepting AI-generated copy blindly, every hook goes through a human review process: **Yes, Edit, or No.**

## What It Does

- **Research:** Collected real coach advertising hooks from Meta Ad Library.
- **Analyze:** Uses Claude to identify the patterns in each hook.
- **Generate:** Creates 15 new hooks based on the research and a sample coach offer.
- **Review:** Lets a human approve, edit, or reject every generated hook.
- **Save:** Stores approved hooks for future use.
- **Rank:** Highlights the top 3 hooks and explains why they stand out.

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/harshinik7/hook-agent
cd hook-agent
```

### 2. Create a virtual environment

**macOS / Linux**

```bash
python3 -m venv venv
source venv/bin/activate
```

**Windows**

```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Claude

This project uses Claude for hook analysis and generation.

Install Claude Code:

https://code.claude.com/docs/en/overview

Open the project directory and start Claude Code:

```bash
claude
```

Log in with your Claude account and follow the prompts.

**If the application uses the Anthropic API directly:** You will also need an API key from https://console.anthropic.com/. Add it to your environment configuration as `ANTHROPIC_API_KEY`. Claude Code login alone does not provide API access.

### 5. Run the application

```bash
python3 agent.py
```

This opens the finished hooks without a Claude login. You only need Claude to write new hooks or label the ads again.

Follow the URL printed in your terminal to open the application in your browser.

On Windows, use:

```bash
python agent.py
```

## How to Use Hook Agent

### 1. Learn from real ads

Start with the **Learn** section.

- Review the collected coach advertisements.
- Explore the original hooks.
- See how Claude labels each hook.
- Identify recurring patterns across the ads.

Each hook is analyzed for:

| Attribute | What it identifies |
|---|---|
| Pain | The problem or frustration addressed |
| Promise | The result or transformation offered |
| Number | Numbers, statistics, or specific figures |
| Curiosity | Elements that create interest or a knowledge gap |
| Target audience | The people the hook speaks to |

### 2. Set up the coach offer

Go to the **Offer** section.

The project includes a sample coach profile and offer sheet, including synthetic student results.

These details give Claude context about:
- The coach and their audience
- The problem the offer solves
- The transformation being promised
- The offer's key benefits
- Supporting student results

The sample coach information and student results are synthetic and are used only for this demonstration.

### 3. Generate new hooks

Use the hook generation option in the Offer section to create 15 new hooks.

Claude uses:
- Patterns identified from the real advertisements
- The sample coach's offer
- The target audience and problems
- The promise and supporting details

The goal is to create hooks that are inspired by proven advertising patterns without simply copying existing ads.

### 4. Review and approve

Go to the **Approve** section.

Each generated hook can be:

- **Yes:** Approve the hook.
- **Edit:** Make changes before deciding.
- **No:** Reject the hook.

Approved hooks are saved so they can be accessed later.

### 5. See the top 3 hooks

Open the **Top 3** section to see the strongest selected hooks and why they stand out.

The report highlights elements such as:
- Clear audience targeting
- Strong problem identification
- Specific and compelling promises
- Curiosity and attention-grabbing language

## Research & Findings

The research examines coach advertisements from India using Meta Ad Library.

**Research snapshot**

- 73 real coach advertisements reviewed.
- 49 advertisements started within the last 90 days.
- 24 older advertisements were still running.

The research explored the relationship between hook characteristics and observable advertising patterns.

### Patterns observed

| Hook characteristic | Strong hooks | Other hooks |
|---|---:|---:|
| Identifies a specific audience (newer ads) | 6 of 7 | 12 of 42 |
| Names a specific problem (newer ads) | 6 of 7 | 20 of 42 |
| Makes a clear promise (all reviewed ads) | 12 of 24 | 15 of 49 |

For this analysis, a hook was classified as strong when the associated ad had been running for 180+ days or the hook appeared in 4+ live advertisements.

**Important:** Meta Ad Library does not provide actual conversion rates, revenue, or complete campaign performance. These observations are research signals, not proof that a particular hook caused better results.

## Tools Used

| Tool | Purpose |
|---|---|
| Python | Core application logic |
| HTML, CSS and JavaScript | Plain review page, served by Python |
| Claude | Hook analysis and generation |
| Claude Code | Development assistance |
| Meta Ad Library | Real advertisement research |
| CSV | Storing research and approved hooks |

## Data & Research Integrity

This project keeps real research separate from synthetic demonstration data.

- **Real data:** Publicly available coach advertisements collected from Meta Ad Library.
- **Synthetic data:** Sample coach profile, offer details, and student results created for this challenge.
- **AI-generated content:** New hooks generated using Claude.
- **Human decisions:** Every generated hook is reviewed before approval.

No advertisements were published or run as part of this project. Synthetic student results are not represented as real customer outcomes.

## Project Structure

```text
hook-agent/
│
├── agent.py              # Application entry point
├── requirements.txt      # Python dependencies
├── data/                 # Research and sample data
├── output/               # Generated and approved hooks
└── README.md             # Project documentation
```

The exact files and folders may vary with the implementation.

## What's Next?

The next step is to connect actual campaign performance data, such as leads, cost per lead, and conversions.

This would allow Hook Agent to move beyond identifying promising patterns in advertisements and learn which hooks perform best in real campaigns.

---
