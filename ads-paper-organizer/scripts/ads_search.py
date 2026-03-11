#!/usr/bin/env python3
"""
NASA ADS Paper Search CLI

Search NASA ADS and output results as Markdown.
Uses curl for HTTP requests (more reliable SSL handling).
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.parse
from datetime import datetime


def get_env_config():
    """Get API configuration from environment variables."""
    token = os.environ.get("NASAADS_TOKEN")
    url = os.environ.get("NASAADS_URL", "https://api.adsabs.harvard.edu/v1/search/query")

    if not token:
        print("Error: NASAADS_TOKEN environment variable not set.", file=sys.stderr)
        print("Get your token at: https://ui.adsabs.harvard.edu/user/settings/token", file=sys.stderr)
        sys.exit(1)

    return token, url


def build_query(args):
    """Build ADS query string from arguments."""
    parts = []

    if args.keyword:
        for kw in args.keyword:
            parts.append(f'abs:"{kw}"')

    if args.author:
        for author in args.author:
            parts.append(f'author:"{author}"')

    if args.year:
        parts.append(f"year:{args.year}")

    if args.refereed:
        parts.append("property:refereed")

    if args.journal:
        parts.append(f"bibstem:{args.journal}")

    query = " AND ".join(parts) if parts else "*:*"
    return query


def search_ads(query: str, token: str, url: str, rows: int = 50, start: int = 0) -> dict:
    """Execute ADS API search using curl and return results."""
    params = {
        "q": query,
        "fl": "title,author,year,bibcode,doi,identifier,pub,abstract,citation_count",
        "rows": rows,
        "start": start,
        "sort": "date desc"
    }

    full_url = f"{url}?{urllib.parse.urlencode(params)}"

    # Use curl for the request (more reliable SSL handling)
    result = subprocess.run(
        [
            "curl", "-s", "-X", "GET",
            "-H", f"Authorization: Bearer {token}",
            full_url
        ],
        capture_output=True,
        text=True,
        timeout=60
    )

    if result.returncode != 0:
        print(f"Error: curl failed with code {result.returncode}", file=sys.stderr)
        print(result.stderr, file=sys.stderr)
        sys.exit(1)

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as e:
        print(f"Error: Failed to parse JSON response: {e}", file=sys.stderr)
        print(f"Response: {result.stdout[:500]}", file=sys.stderr)
        sys.exit(1)

    # Check for API error
    if "error" in data:
        print(f"API Error: {data.get('error', 'Unknown error')}", file=sys.stderr)
        sys.exit(1)

    return data


def format_authors(authors: list, max_authors: int = 5) -> str:
    """Format author list for display."""
    if not authors:
        return "Unknown"

    if len(authors) > max_authors:
        return "; ".join(authors[:max_authors]) + " et al."
    return "; ".join(authors)


def get_arxiv_id(identifiers: list) -> str | None:
    """Extract arXiv ID from identifier list."""
    if not identifiers:
        return None
    for ident in identifiers:
        if isinstance(ident, str) and ident.startswith("arXiv:"):
            return ident.replace("arXiv:", "")
    return None


def generate_markdown(docs: list, query_desc: str, total_found: int, include_abstract: bool = False) -> str:
    """Generate Markdown output from search results."""
    date_str = datetime.now().strftime("%Y-%m-%d")

    lines = [
        f"# ADS 论文列表：{query_desc}",
        f"*检索时间：{date_str} | 共 {total_found} 篇（显示 {len(docs)} 篇）*",
        "",
        "---",
        ""
    ]

    for i, doc in enumerate(docs, 1):
        title = doc.get("title", ["Unknown Title"])[0] if isinstance(doc.get("title"), list) else doc.get("title", "Unknown Title")
        authors = doc.get("author", [])
        year = doc.get("year", "N/A")
        bibcode = doc.get("bibcode", "")
        doi = doc.get("doi", [])
        identifiers = doc.get("identifier", [])
        pub = doc.get("pub", "N/A")
        abstract = doc.get("abstract", "")
        citation_count = doc.get("citation_count", 0)

        arxiv_id = get_arxiv_id(identifiers)

        lines.append(f"## {i}. {title}")
        lines.append(f"- **作者**：{format_authors(authors)}")
        lines.append(f"- **年份**：{year}")
        lines.append(f"- **期刊**：{pub}")
        lines.append(f"- **引用**：{citation_count}")

        if bibcode:
            lines.append(f"- **ADS**：[{bibcode}](https://ui.adsabs.harvard.edu/abs/{bibcode})")

        if arxiv_id:
            lines.append(f"- **arXiv**：[{arxiv_id}](https://arxiv.org/abs/{arxiv_id})")

        if doi:
            doi_str = doi[0] if isinstance(doi, list) else doi
            lines.append(f"- **DOI**：[{doi_str}](https://doi.org/{doi_str})")

        if include_abstract and abstract:
            lines.append(f"- **摘要**：{abstract[:300]}...")

        lines.append("")
        lines.append("---")
        lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Search NASA ADS and output results as Markdown",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Search by keyword
  %(prog)s -k "gravitational waves" -y 2020-2024

  # Search by author
  %(prog)s -a "Einstein, A"

  # Combined search with filters
  %(prog)s -k "black holes" -a "Hawking" -y 1990-2000 --refereed

  # Search specific journal
  %(prog)s -k "dark matter" --journal ApJ --rows 100
"""
    )

    parser.add_argument("-k", "--keyword", action="append", help="Keyword to search in abstract (can use multiple times)")
    parser.add_argument("-a", "--author", action="append", help="Author name: 'Last, First' (can use multiple times)")
    parser.add_argument("-y", "--year", help="Year or range: 2024 or 2020-2024")
    parser.add_argument("-j", "--journal", help="Journal abbreviation (e.g., ApJ, MNRAS)")
    parser.add_argument("--refereed", action="store_true", help="Refereed publications only")
    parser.add_argument("--rows", type=int, default=50, help="Number of results (default: 50, max: 2000)")
    parser.add_argument("--start", type=int, default=0, help="Start index for pagination")
    parser.add_argument("--abstract", action="store_true", help="Include abstracts in output")
    parser.add_argument("-o", "--output", help="Output file (default: stdout)")
    parser.add_argument("--json", action="store_true", help="Output raw JSON instead of Markdown")

    args = parser.parse_args()

    if not args.keyword and not args.author:
        parser.error("At least one --keyword or --author is required")

    token, url = get_env_config()
    query = build_query(args)

    # Build query description for output
    desc_parts = []
    if args.keyword:
        desc_parts.append(f"关键词: {', '.join(args.keyword)}")
    if args.author:
        desc_parts.append(f"作者: {', '.join(args.author)}")
    if args.year:
        desc_parts.append(f"年份: {args.year}")
    if args.refereed:
        desc_parts.append("同行评审")
    query_desc = " | ".join(desc_parts)

    print(f"Searching ADS: {query}", file=sys.stderr)

    result = search_ads(query, token, url, rows=args.rows, start=args.start)
    docs = result["response"]["docs"]
    total_found = result["response"]["numFound"]

    print(f"Found {total_found} papers, returning {len(docs)}", file=sys.stderr)

    if args.json:
        output = json.dumps(result, indent=2, ensure_ascii=False)
    else:
        output = generate_markdown(docs, query_desc, total_found, include_abstract=args.abstract)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"Output saved to: {args.output}", file=sys.stderr)
    else:
        print(output)


if __name__ == "__main__":
    main()