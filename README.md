# Hook Agent

An AI-powered tool that studies real coaching ads, identifies patterns in their opening lines, and generates new advertising hooks for a sample coach. Every generated hook goes through human review before approval.

**[View Top 3 Hooks] · [View All Approved Hooks]**

## Setup & Run

1. Download or clone this repository.
2. Navigate to the project directory in Terminal.
3. Create and activate a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Start the application:

   ```bash
   python3 agent.py
   ```

6. Open the local URL displayed in the terminal in your browser.

   **Windows:** Use `python` instead of `python3`, and activate the environment with `.venv\Scripts\activate`.

## Using the Application

The application has four main sections:

1. **Learn:** Explore the collected advertisements, their AI-generated breakdowns, and the patterns identified across them.
2. **Offer:** Review or edit the sample coach's offer details, including the target audience, webinar, program price, and student results.
3. **Approve:** Generate 15 hooks and review each one using Yes, Edit, or No. Approved hooks are saved for export.
4. **Top 3:** Review the three recommended hooks and the reasoning behind their selection. View and export all approved hooks.

### Generating New Hooks

Hook generation requires Claude Code to be installed and authenticated.

1. Install [Claude Code](https://code.claude.com/docs/en/setup) and complete authentication.
2. Open the project directory in your terminal and start Claude Code.
3. Navigate to the Offer section in the application.
4. Select **Save and write 15 hooks**.

Claude uses the coach's offer details and patterns learned from the collected advertisements to generate new hooks.

## Research & Findings

I collected and analyzed **73 real coaching advertisements from India's Meta Ad Library**.

- 49 advertisements started within the last 90 days.
- 24 older advertisements were still active, providing additional examples of longer-running creative approaches.

### Patterns Identified

- **Audience specificity:** Among newer ads, 6 of 7 strong hooks explicitly identified their audience, compared with 12 of 42 other hooks.
- **Problem-focused openings:** 6 of 7 strong newer hooks named a specific problem, compared with 20 of 42 other hooks.
- **Clear outcomes:** Across the full dataset, 12 of 24 strong hooks communicated a clear result, compared with 15 of 49 other hooks.

For this analysis, a hook was classified as strong if its advertisement had been running for at least 180 days or the hook appeared in at least four active ads.

These are indicators of creative patterns, not proof of advertising performance. Meta does not publicly disclose conversion rates or lead costs for these ordinary commercial ads.

## Notes & Limitations

- Advertising examples were collected from the public Meta Ad Library.
- Claude performed the hook analysis and generation.
- Human review is required before a hook is approved.
- The sample coach and all student results are synthetic and created for demonstration purposes. They must not be represented as real testimonials or used as factual advertising claims.

## What I'd Build Next

Integrate actual campaign performance data, particularly cost per lead and conversion rates, so the system can learn which hook patterns generate measurable business results rather than relying only on advertising longevity and creative analysis.
