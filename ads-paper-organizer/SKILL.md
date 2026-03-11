---
name: ads-paper-organizer
description: Use this skill to search and organize astronomy papers from NASA ADS (Astrophysics Data System). Trigger whenever the user wants to find papers on NASA/ADS by keyword or author name, collect paper links, or generate a Markdown reading list from ADS search results. Also use when the user says things like "帮我在ADS上找论文", "整理ADS论文链接", "搜索天文论文", or any request involving NASA ADS paper retrieval and organization.
---

# NASA ADS Paper Organizer

Search NASA ADS and produce a clean Markdown file with paper titles and links.

## Prerequisites

The skill uses environment variables for API access:
- `NASAADS_TOKEN` — Your ADS API token (required)
- `NASAADS_URL` — ADS API endpoint (optional, defaults to `https://api.adsabs.harvard.edu/v1/search/query`)

If `NASAADS_TOKEN` is not set, ask the user:
> "请设置 NASAADS_TOKEN 环境变量。Token 可在 https://ui.adsabs.harvard.edu/user/settings/token 获取"

## Tool

This skill uses `scripts/ads_search.py` — a CLI tool for ADS queries.

**Basic usage:**
```bash
python scripts/ads_search.py -k "gravitational waves" -y 2020-2024
```

**Options:**
| Flag | Description |
|------|-------------|
| `-k, --keyword` | Search keyword (repeatable) |
| `-a, --author` | Author: "Last, First" (repeatable) |
| `-y, --year` | Year or range: 2024 or 2020-2024 |
| `-j, --journal` | Journal abbreviation (ApJ, MNRAS, etc.) |
| `--refereed` | Refereed publications only |
| `--rows N` | Number of results (default 50, max 2000) |
| `--abstract` | Include abstracts in output |
| `-o, --output FILE` | Save to file instead of stdout |
| `--json` | Output raw JSON |

## Workflow

1. **Understand the request** — User may specify keywords, authors, year range, journal, etc.

2. **Build the query** — Map user input to CLI flags:
   - Keywords → `-k "keyword"`
   - Authors → `-a "Last, First"`
   - Year range → `-y 2020-2024`
   - Refereed only → `--refereed`

3. **Run the script** — Execute from the skill directory:
   ```bash
   cd /Users/maixiaofeng/.claude/skills/ads-paper-organizer
   python scripts/ads_search.py -k "dark matter" -y 2023-2024 --refereed -o ~/Desktop/ads_results.md
   ```

4. **Present results** — Show the user the output file location.

## Examples

**Keyword search:**
```bash
python scripts/ads_search.py -k "gravitational waves" -y 2020-2024 --refereed
```

**Author search:**
```bash
python scripts/ads_search.py -a "Einstein, A" --rows 100
```

**Combined search:**
```bash
python scripts/ads_search.py -k "black holes" -a "Hawking" -y 1990-2000 --refereed
```

**Specific journal:**
```bash
python scripts/ads_search.py -k "dark matter" --journal ApJ --rows 100
```

5. **Optional** - Download the PDF file.
If the user ask you to download the PDF file, download it with the command like
```bash
curl -L -o <NAME_OF_THE_PAPER> "https://arxiv.org/pdf/<ARXIV_ID>"
```

## Output Format

The script generates Markdown:
```markdown
# ADS 论文列表：关键词: dark matter | 年份: 2023-2024 | 同行评审
*检索时间：2026-03-06 | 共 123 篇（显示 50 篇）*

---

## 1. Full Paper Title
- **作者**：Last1, F.; Last2, F. et al.
- **年份**：2024
- **期刊**：ApJ
- **引用**：42
- **ADS**：[2024ApJ...900..123A](https://ui.adsabs.harvard.edu/abs/2024ApJ...900..123A)
- **arXiv**：[2401.12345](https://arxiv.org/abs/2401.12345)
- **DOI**：[10.1234/apj.2024.123](https://doi.org/10.1234/apj.2024.123)

---

## 2. ...
```

## Notes

- If results are truncated, suggest increasing `--rows` or using `--start` for pagination
- For invalid token (401 error), guide user to check `NASAADS_TOKEN`
- Author format: `"Last, First"` or `"Last, F"` for initials
- Max results per query: 2000 (use pagination for larger sets)