#!/usr/bin/env python3
"""
Fetch arXiv astro-ph new submissions and filter by subject.
"""

import subprocess
import re
import os
from datetime import datetime
from typing import NamedTuple


class Paper(NamedTuple):
    arxiv_id: str
    title: str
    authors: list[str]
    abstract: str
    link: str


def fetch_page_date() -> datetime | None:
    """
    Fetch the arXiv astro-ph new page and extract the submission date.

    Returns the date from the page header, or None if not found.
    """
    url = "https://arxiv.org/list/astro-ph/new"

    try:
        result = subprocess.run(
            ["curl", "-s", "-A", "Mozilla/5.0", url],
            capture_output=True,
            text=True,
            timeout=60
        )
        html = result.stdout
    except subprocess.TimeoutExpired:
        raise RuntimeError("Timeout fetching arXiv")
    except Exception as e:
        raise RuntimeError(f"Failed to fetch arXiv: {e}")

    # arXiv shows: "Showing new listings for Thursday, 5 March 2026"
    # Look for this specific pattern first (most reliable)
    header_match = re.search(
        r'Showing new listings for \w+,\s*(\d{1,2})\s+(\w+)\s+(\d{4})',
        html
    )
    if header_match:
        day = int(header_match.group(1))
        month_str = header_match.group(2)
        year = int(header_match.group(3))

        month_map = {
            'January': 1, 'February': 2, 'March': 3, 'April': 4,
            'May': 5, 'June': 6, 'July': 7, 'August': 8,
            'September': 9, 'October': 10, 'November': 11, 'December': 12,
            'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4, 'May': 5, 'Jun': 6,
            'Jul': 7, 'Aug': 8, 'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12
        }

        month_str_lower = month_str.lower()
        month_lookup = {k.lower(): v for k, v in month_map.items()}

        if month_str_lower in month_lookup:
            try:
                return datetime(year, month_lookup[month_str_lower], day)
            except ValueError:
                pass

    return None


def check_existing_file(date: datetime) -> str | None:
    """
    Check if a file for the given date already exists.

    Returns the filename if it exists, None otherwise.
    """
    filename = f"astroph-{date.strftime('%Y-%m-%d')}.md"
    if os.path.exists(filename):
        return filename
    return None


def fetch_new_submissions() -> list[Paper]:
    """Fetch new submissions from arXiv astro-ph using curl."""
    url = "https://arxiv.org/list/astro-ph/new"

    try:
        result = subprocess.run(
            ["curl", "-s", "-A", "Mozilla/5.0", url],
            capture_output=True,
            text=True,
            timeout=60
        )
        html = result.stdout
    except subprocess.TimeoutExpired:
        raise RuntimeError("Timeout fetching arXiv")
    except Exception as e:
        raise RuntimeError(f"Failed to fetch arXiv: {e}")

    # Parse the HTML to extract papers
    papers = []

    # Pattern to find the new submissions section (inside <dl id='articles'>)
    # First find the dl with articles
    dl_match = re.search(r"<dl id=['\"]articles['\"]>(.*?)</dl>", html, re.DOTALL)
    if not dl_match:
        raise RuntimeError("Could not find articles list on arXiv page")

    articles_html = dl_match.group(1)

    # Split by <dt> to get individual entries
    # Each paper is: <dt>...</dt><dd>...</dd>
    dt_blocks = re.split(r'<dt>', articles_html)[1:]  # Skip first empty

    for dt_block in dt_blocks:
        try:
            # Find the <dd> that follows this <dt>
            # The dd content is everything until the next <dt> or end
            dd_match = re.search(r'</dt>\s*<dd>(.*?)(?:<dt>|$)', dt_block, re.DOTALL)
            if not dd_match:
                continue
            dd_content = dd_match.group(1)

            # Extract arxiv id from the dt part
            id_match = re.search(r'href\s*=\s*"/abs/(\d+\.\d+)"', dt_block)
            if not id_match:
                continue
            arxiv_id = id_match.group(1)
            link = f"https://arxiv.org/abs/{arxiv_id}"

            # Extract title
            title_match = re.search(
                r"<div class=['\"]list-title[^'\"]*['\"][^>]*>(.*?)</div>",
                dd_content, re.DOTALL
            )
            if not title_match:
                continue
            title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip()
            title = re.sub(r'\s+', ' ', title)
            # Remove "Title:" prefix if present
            if title.startswith('Title:'):
                title = title[6:].strip()

            # Extract authors
            authors_match = re.search(
                r"<div class=['\"]list-authors[^'\"]*['\"][^>]*>(.*?)</div>",
                dd_content, re.DOTALL
            )
            authors = []
            if authors_match:
                author_links = re.findall(r'<a[^>]*>([^<]+)</a>', authors_match.group(1))
                authors = [a.strip() for a in author_links]

            # Extract abstract (in <p class='mathjax'>)
            abstract_match = re.search(
                r"<p class=['\"]mathjax[^'\"]*['\"][^>]*>(.*?)</p>",
                dd_content, re.DOTALL
            )
            if not abstract_match:
                # Fallback: find any <p> tag
                abstract_match = re.search(r'<p[^>]*>(.*?)</p>', dd_content, re.DOTALL)
            abstract = re.sub(r'<[^>]+>', '', abstract_match.group(1) if abstract_match else '').strip()
            abstract = re.sub(r'\s+', ' ', abstract)

            if title and abstract:
                papers.append(Paper(
                    arxiv_id=arxiv_id,
                    title=title,
                    authors=authors,
                    abstract=abstract,
                    link=link
                ))
        except Exception as e:
            print(f"Warning: Failed to parse paper: {e}")
            continue

    return papers


def filter_by_subject(papers: list[Paper], subject: str, extragalactic_exclude: bool = True) -> list[Paper]:
    """
    Filter papers by subject.

    For galactic star formation:
    - Include: Milky Way star formation, nearby galaxy star formation
    - Exclude: Extragalactic star formation history (high-z, cosmic SFH, etc.)
    """
    # Keywords that strongly indicate galactic star formation
    keywords_strong = [
        'molecular cloud',
        'giant molecular cloud',
        'protostellar',
        'protostar',
        'young stellar object',
        'YSO',
        'star-forming region',
        'star forming region',
        'star cluster formation',
        'protocluster',
        'dense core',
        'pre-stellar',
        'prestellar',
        'starless core',
        'filamentary cloud',
        'pre-main sequence',
        'HII region',
        'H II region',
        'ionized region',
        'stellar nurser',
    ]

    # Keywords that indicate star formation context
    keywords_context = [
        'star formation',
        'stellar feedback',
        'accretion',
        'outflow',
    ]

    # Keywords that indicate Milky Way or nearby galaxies
    keywords_nearby = [
        'milky way',
        'galactic plane',
        'spiral arm',
        'local group',
        'lmc',
        'smc',
        'large magellanic cloud',
        'small magellanic cloud',
        'andromeda',
        'm31',
        'm33',
        'ngc 253',
        'nearby galaxy',
        'local universe',
        'orion',
        'taurus',
        'perseus',
        'ophiuchus',
        'serpens',
        'aquila',
        'cygnus',
        'carina',
    ]

    # Keywords to exclude - extragalactic star formation history
    keywords_extragalactic_exclude = [
        'star formation history',
        'cosmic star formation',
        'star formation rate density',
        'main sequence galaxy',
        'high-z',
        'high redshift',
        'z >',
        'z=',
        'z ~',
        'distant galaxy',
        'early universe',
        'cosmic noon',
        'peak of star formation',
        'quenching',
        'quenched',
        'extragalactic survey',
        'extragalactic legacy',
        'goods-s',
        'goods-n',
        'cosmos field',
        'candels',
        '3d-hst',
        'hubble deep',
        'hubble legacy field',
        'z ~ 0.',
        'redshift z',
        'at z =',
        'at z~',
        'galaxies at z',
        'galaxy at z',
    ]

    filtered = []
    for paper in papers:
        text = (paper.title + ' ' + paper.abstract).lower()

        # Check for strong star formation keywords
        has_strong_keyword = any(kw.lower() in text for kw in keywords_strong)

        # Check for context keywords + nearby galaxy keywords
        has_context = any(kw.lower() in text for kw in keywords_context)
        is_nearby = any(kw.lower() in text for kw in keywords_nearby)

        # Check for extragalactic SFH to exclude
        is_extragalactic_sfh = any(kw.lower() in text for kw in keywords_extragalactic_exclude)

        # Decision logic
        if has_strong_keyword:
            if extragalactic_exclude and is_extragalactic_sfh:
                continue
            filtered.append(paper)
        elif has_context and is_nearby:
            if extragalactic_exclude and is_extragalactic_sfh:
                continue
            filtered.append(paper)

    return filtered


def format_paper_summary(paper: Paper) -> str:
    """Format a paper for markdown output."""
    lines = []
    lines.append(f"## {paper.title}")
    lines.append(f"")
    lines.append(f"**arXiv:** [{paper.arxiv_id}]({paper.link})")
    lines.append(f"")
    lines.append(f"**Authors:** {', '.join(paper.authors[:4])}")
    if len(paper.authors) > 4:
        lines[-1] += " et al."
    lines.append(f"")
    lines.append(f"**Abstract:**")
    lines.append(f"")
    lines.append(paper.abstract)
    lines.append(f"")
    lines.append(f"**Summary:**")
    lines.append(f"")
    lines.append(f"- **Goal:** [To be filled]")
    lines.append(f"- **Data:** [To be filled]")
    lines.append(f"- **Conclusion:** [To be filled]")
    lines.append(f"")
    lines.append("---")
    lines.append(f"")
    return '\n'.join(lines)


def generate_markdown(papers: list[Paper], date: datetime | None = None) -> str:
    """Generate the full markdown file content."""
    if date is None:
        date = datetime.now()

    lines = []
    lines.append(f"# astro-ph New Submissions - {date.strftime('%Y-%m-%d')}")
    lines.append(f"")
    lines.append(f"Galactic star formation papers filtered from today's new submissions.")
    lines.append(f"")
    lines.append(f"Found {len(papers)} matching paper(s).")
    lines.append(f"")
    lines.append("---")
    lines.append(f"")

    for paper in papers:
        lines.append(format_paper_summary(paper))

    return '\n'.join(lines)


def main():
    """Main entry point."""
    # First, fetch the page and extract the date
    print("Checking arXiv astro-ph page date...")
    page_date = fetch_page_date()

    if page_date is None:
        print("Warning: Could not determine page date, using today's date")
        page_date = datetime.now()

    date_str = page_date.strftime('%Y-%m-%d')
    print(f"Page date: {date_str}")

    # Check if we already have a file for this date
    existing_file = check_existing_file(page_date)
    if existing_file:
        print(f"\nNo update yet. Summary file already exists: {existing_file}")
        return

    # Proceed with fetching papers
    print("Fetching astro-ph new submissions...")
    papers = fetch_new_submissions()
    print(f"Found {len(papers)} total papers")

    print("Filtering for galactic star formation...")
    filtered = filter_by_subject(papers, "galactic star formation")
    print(f"Found {len(filtered)} matching papers")

    if not filtered:
        print("No matching papers found today.")
        return

    # Generate markdown
    markdown = generate_markdown(filtered, page_date)

    # Save to file
    filename = f"astroph-{page_date.strftime('%Y-%m-%d')}.md"
    with open(filename, 'w') as f:
        f.write(markdown)

    print(f"Saved to {filename}")

    # Print summary
    for paper in filtered:
        print(f"  - {paper.title}")


if __name__ == "__main__":
    main()