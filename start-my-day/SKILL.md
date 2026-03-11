---
name: start-my-day
description: Browse arXiv astro-ph new submissions for galactic star formation papers. Use when the user mentions 'whats new on arxiv', '今日论文', 'start my day', or asks about new papers in astro-ph. Filters for Milky Way and nearby galaxy star formation (observation or simulation), excludes extragalactic star formation history and quenching studies. Creates a markdown summary with goal/data/conclusion breakdown.
---

# Start My Day - arXiv astro-ph Star Formation Papers

This skill fetches the latest astro-ph new submissions from arXiv, filters for galactic star formation papers, and creates a structured markdown summary with AI-generated summaries.

## What it does
**NOTE: When you fetch arXiv content, use the 'fetch_arxiv.py' script in the skill.**

1. Checks the arXiv page date and skips if a summary for that date already exists
2. Fetches new submissions from https://arxiv.org/list/astro-ph/new
3. Filters for papers about **galactic star formation** (Milky Way and nearby galaxies)
4. Excludes extragalactic star formation history papers and quenching studies
5. Creates a markdown file `astroph-yyyy-mm-dd.md` with:
   - Paper title and arXiv link
   - First 4 authors
   - Full abstract
   - **AI-generated summary**: Goal, Data, Conclusion
6. Updates README.md with a link to the new file, commits and pushes to GitHub

## Subject Filter

**Include:**
- Star formation in the Milky Way
- Star formation in nearby galaxies (LMC, SMC, M31, M33, NGC 253, Local Group)
- Molecular clouds, protostellar objects, YSOs, protostars
- Star-forming regions, stellar clusters, HII regions
- Pre-main sequence stars, protoplanetary disks
- Observations and simulations
- AI/Deeplearning methods used in any astrophysical subject

**Exclude:**
- star formation in extragalactic galaxies
- Cosmic star formation history
- High-redshift star formation
- Star formation rate density across cosmic time
- Extragalactic surveys focused on SFH

## How to use

When this skill triggers:

### Step 1: Check for updates

Run the bundled script to check the arXiv page:

```bash
cd /Users/maixiaofeng/Desktop/obsidian/arxiv-daily
python /Users/maixiaofeng/.claude/skills/start-my-day/scripts/fetch_arxiv.py
```

The script will:
1. Fetch the arXiv astro-ph new submissions page
2. Extract the submission date from the page
3. Check if `astroph-{date}.md` already exists
4. If it exists: Print "No update yet." and stop
5. If not: Proceed to fetch and filter papers

### Step 2: Review fetched papers

If new papers are found, the script creates `astroph-yyyy-mm-dd.md` with paper metadata and placeholder summaries.

### Step 3: Generate summaries

For each paper in the markdown file, read the abstract and generate a structured summary:

- **Goal:** What scientific question is the paper trying to answer? What problem does it address?
- **Data:** What observations, simulations, instruments, or datasets were used?
- **Conclusion:** What did they find? What are the main results?

Replace the `[To be filled]` placeholders with your generated summaries.

### Step 4: Update README and commit

After generating summaries, update the repository:

1. **Update README.md**: Add a hyperlink to the new summary file as a new line after the existing content:
   ```markdown
   - [YYYY-MM-DD](astroph-YYYY-MM-DD.md)
   ```

2. **Git commit and push**:
   ```bash
   git add astroph-YYYY-MM-DD.md README.md
   git commit -m "Add astro-ph summary for YYYY-MM-DD"
   git push
   ```

### Step 5: Present to user

Show the user the generated markdown file or summarize the key findings.

## Output format

The markdown file has this structure:

```markdown
# astro-ph New Submissions - 2024-01-15

Galactic star formation papers filtered from today's new submissions.

Found 3 matching paper(s).

---

## Paper Title Here

**arXiv:** [2401.12345](https://arxiv.org/abs/2401.12345)

**Authors:** First Author, Second Author, Third Author, Fourth Author et al.

**Abstract:**

[Full abstract text]

**Summary:**

- **Goal:** [AI-generated summary of the scientific goal]
- **Data:** [AI-generated summary of the data/methods used]
- **Conclusion:** [AI-generated summary of the main findings]

---

[... more papers ...]
```

## Notes
- The summary files are saved in `/Users/maixiaofeng/Desktop/obsidian/arxiv-daily` (a git repository)
- Always update README.md with a link to new summaries, then commit and push to GitHub
- It fetches from arXiv directly, so it requires internet access
- If no matching papers are found, it will report that
- The filtering uses keyword matching on title and abstract
- The summary generation is done by Claude after the papers are fetched