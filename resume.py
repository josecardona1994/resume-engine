#!/usr/bin/env python3
"""Resume Engine — AI-powered resume generator with LinkedIn sync."""

import base64
import os
import sys
from pathlib import Path

import typer
import yaml
from dotenv import load_dotenv
from jinja2 import Environment, FileSystemLoader
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm

load_dotenv()

app = typer.Typer(help="Resume Engine — generate, update and sync your resume.")
console = Console()

BASE_DIR = Path(__file__).parent
PROFILE_PATH = BASE_DIR / "profile.yaml"
TEMPLATE_DIR = BASE_DIR / "templates"
OUTPUT_DIR = BASE_DIR / "output"


# ── Helpers ─────────────────────────────────────────────────────────────────

def load_profile() -> dict:
    with open(PROFILE_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def save_profile(data: dict) -> None:
    with open(PROFILE_PATH, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)


def _get_icon_uri(slug: str, color: str) -> str:
    """Download SVG icon once, inject color, cache, return as base64 data URI."""
    import re
    import urllib.request

    icons_dir = BASE_DIR / "icons"
    icons_dir.mkdir(exist_ok=True)
    cache_file = icons_dir / f"{slug}_{color}.b64"

    if cache_file.exists():
        return f"data:image/svg+xml;base64,{cache_file.read_text()}"

    ua = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    urls = [
        f"https://cdn.jsdelivr.net/npm/simple-icons@latest/icons/{slug}.svg",
        f"https://cdn.simpleicons.org/{slug}/{color}",
    ]
    for url in urls:
        try:
            req = urllib.request.Request(url, headers=ua)
            with urllib.request.urlopen(req, timeout=8) as resp:
                svg_text = resp.read().decode("utf-8")

            # Inject fill color
            hex_color = f"#{color}"
            if "fill=" in svg_text:
                svg_text = re.sub(r'fill="[^"]*"', f'fill="{hex_color}"', svg_text, count=1)
            else:
                svg_text = svg_text.replace("<path ", f'<path fill="{hex_color}" ', 1)

            b64 = base64.b64encode(svg_text.encode("utf-8")).decode()
            cache_file.write_text(b64)
            return f"data:image/svg+xml;base64,{b64}"
        except Exception:
            continue

    return ""


def _embed_icons(profile: dict) -> dict:
    """Add icon_uri to each skill entry so template doesn't need CDN."""
    import copy
    p = copy.deepcopy(profile)
    for key in ("skills", "non_cert_skills"):
        for skill in p.get(key, []):
            if isinstance(skill, dict) and skill.get("icon"):
                skill["icon_uri"] = _get_icon_uri(skill["icon"], skill.get("color", "444444"))
    return p


def render_html(profile: dict) -> str:
    p = _embed_icons(profile)
    env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)))
    template = env.get_template("resume.html")
    return template.render(**p)


# ── Commands ─────────────────────────────────────────────────────────────────

@app.command()
def generate(
    fmt: str = typer.Option("both", "--format", "-f", help="pdf | docx | both"),
):
    """Generate resume in PDF, DOCX, or both formats."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    profile = load_profile()

    if fmt in ("pdf", "both"):
        _generate_pdf(profile)
    if fmt in ("docx", "both"):
        _generate_docx(profile)

    console.print(Panel("[bold green]Resume generated![/]  Check [cyan]output/[/]", expand=False))


def _generate_pdf(profile: dict) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        console.print("[red]Playwright not installed. Run: pip install playwright && playwright install chromium[/]")
        return

    html = render_html(profile)
    html_path = OUTPUT_DIR / "resume.html"
    html_path.write_text(html, encoding="utf-8")

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(f"file:///{html_path.as_posix()}", wait_until="networkidle")
        page.wait_for_timeout(3000)  # allow CDN icons to load
        page.pdf(
            path=str(OUTPUT_DIR / "resume.pdf"),
            format="A4",
            print_background=True,
            margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
        )
        browser.close()

    console.print("[green]OK[/] PDF -> output/resume.pdf")


def _generate_docx(profile: dict) -> None:
    try:
        from docx import Document
        from docx.shared import Pt, RGBColor, Cm
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement
    except ImportError:
        console.print("[red]python-docx not installed. Run: pip install python-docx[/]")
        return

    doc = Document()

    # Page margins
    for section in doc.sections:
        section.top_margin = Cm(1.5)
        section.bottom_margin = Cm(1.5)
        section.left_margin = Cm(2)
        section.right_margin = Cm(2)

    def add_heading(text, level=1):
        p = doc.add_paragraph()
        run = p.add_run(text.upper())
        run.bold = True
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        # Add bottom border
        pPr = p._p.get_or_add_pPr()
        pBdr = OxmlElement('w:pBdr')
        bottom = OxmlElement('w:bottom')
        bottom.set(qn('w:val'), 'single')
        bottom.set(qn('w:sz'), '4')
        bottom.set(qn('w:space'), '1')
        bottom.set(qn('w:color'), 'DDDDDD')
        pBdr.append(bottom)
        pPr.append(pBdr)
        return p

    # ── Name header ──
    name_p = doc.add_paragraph()
    name_run = name_p.add_run(profile["personal"]["name"])
    name_run.bold = True
    name_run.font.size = Pt(22)
    name_p.paragraph_format.space_after = Pt(2)

    title_p = doc.add_paragraph()
    title_run = title_p.add_run(profile["personal"]["title"].upper())
    title_run.font.size = Pt(9)
    title_run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
    title_p.paragraph_format.space_after = Pt(2)

    p = doc.add_paragraph(profile["personal"].get("email", ""))
    p.add_run("  |  " + profile["personal"].get("phone", ""))
    p.add_run("  |  " + profile["personal"].get("location", ""))
    p.paragraph_format.space_after = Pt(8)

    # ── Profile ──
    add_heading("Profile")
    doc.add_paragraph(profile.get("profile_summary", ""))

    # ── Work Experience ──
    add_heading("Work Experience")
    for job in profile.get("experience", []):
        p = doc.add_paragraph()
        p.add_run(f"{job['period']}  |  ").font.color.rgb = RGBColor(0x88, 0x88, 0x88)
        company_run = p.add_run(job["company"])
        company_run.bold = True
        company_run.font.size = Pt(9)
        p.paragraph_format.space_after = Pt(1)

        title_p = doc.add_paragraph()
        title_run = title_p.add_run(job["title"])
        title_run.italic = True
        title_run.font.size = Pt(9)
        title_p.paragraph_format.space_after = Pt(3)

        for bullet in job.get("bullets", []):
            bp = doc.add_paragraph(bullet, style="List Bullet")
            bp.paragraph_format.space_after = Pt(2)

    # ── Projects ──
    if profile.get("projects"):
        add_heading("Projects")
        for proj in profile["projects"]:
            p = doc.add_paragraph()
            p.add_run(proj["name"]).bold = True
            if proj.get("github"):
                p.add_run(f"  —  {proj['github']}").font.color.rgb = RGBColor(0x88, 0x88, 0x88)
            desc_p = doc.add_paragraph(proj.get("description", ""))
            desc_p.paragraph_format.space_after = Pt(6)

    # ── Education ──
    add_heading("Education")
    for edu in profile.get("education", []):
        p = doc.add_paragraph()
        period_run = p.add_run(f"{edu['period']}  ")
        period_run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
        period_run.font.size = Pt(8)
        inst_run = p.add_run(edu["institution"])
        inst_run.bold = True
        inst_run.font.size = Pt(8)
        p.paragraph_format.space_after = Pt(1)
        dp = doc.add_paragraph(edu["degree"])
        dp.runs[0].italic = True
        dp.runs[0].font.size = Pt(9)
        dp.paragraph_format.space_after = Pt(8)

    # ── Skills ──
    add_heading("Skills")
    skills_text = "  •  ".join(s["name"] for s in profile.get("skills", []))
    doc.add_paragraph(skills_text)

    # ── Certificates ──
    add_heading("Certificates")
    for cert in profile.get("certificates", []):
        doc.add_paragraph(cert, style="List Bullet")

    # ── Languages ──
    add_heading("Languages")
    for lang in profile.get("languages", []):
        p = doc.add_paragraph()
        p.add_run(lang["name"]).bold = True
        p.add_run(f"  —  {lang['level']}").font.color.rgb = RGBColor(0x88, 0x88, 0x88)

    # ── Non-Cert Skills ──
    if profile.get("non_cert_skills"):
        add_heading("Non-Certificate Skills")
        for skill in profile["non_cert_skills"]:
            doc.add_paragraph(skill["name"] if isinstance(skill, dict) else skill, style="List Bullet")

    doc.save(str(OUTPUT_DIR / "resume.docx"))
    console.print("[green]OK[/] DOCX -> output/resume.docx")


@app.command()
def update():
    """Chat with Claude to add a project, certification, or any update."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        console.print("[red]ANTHROPIC_API_KEY not set. Copy .env.example → .env and add your key.[/]")
        raise typer.Exit(1)

    try:
        from anthropic import Anthropic
    except ImportError:
        console.print("[red]anthropic package not installed. Run: pip install anthropic[/]")
        raise typer.Exit(1)

    profile = load_profile()
    profile_yaml = yaml.dump(profile, allow_unicode=True, sort_keys=False)

    console.print(Panel(
        "[bold cyan]Resume Update Assistant[/]\n"
        "Describe what you want to add or change.\n"
        "Examples:\n"
        "  • 'I completed the AWS Cloud Practitioner cert'\n"
        "  • 'I built a web scraper for financial data, link: github.com/...'\n"
        "  • 'Add a skill: Tableau'\n"
        "  • 'Update my phone number to 0400000000'",
        expand=False,
    ))

    user_input = Prompt.ask("\n[bold]What's new?[/]")

    console.print("\n[dim]Thinking...[/]")

    client = Anthropic()

    system_prompt = """You are a professional resume writer assistant.
The user will describe something new to add to their profile (project, certification, skill, job, etc.).
You will update their profile.yaml accordingly.

Rules:
- Write all experience descriptions using strong action verbs (Developed, Built, Designed, Led, Implemented, etc.)
- Quantify achievements where possible
- Keep bullet points concise (one line each)
- For projects: create a clear, professional 2-3 sentence description
- For skills: add an appropriate simple-icons slug and hex color (without #)
- Return ONLY valid YAML — no markdown fences, no explanations, just the YAML
- Preserve all existing data; only add/modify what the user asked"""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        system=system_prompt,
        messages=[{
            "role": "user",
            "content": f"""Current profile.yaml:
{profile_yaml}

User wants to add/update: {user_input}

Return the complete updated profile.yaml."""
        }]
    )

    updated_yaml_str = response.content[0].text.strip()

    try:
        new_profile = yaml.safe_load(updated_yaml_str)
    except yaml.YAMLError as e:
        console.print(f"[red]Claude returned invalid YAML: {e}[/]")
        raise typer.Exit(1)

    save_profile(new_profile)
    console.print("[green]OK[/] Profile updated!")

    if Confirm.ask("\nRegenerate resume now?", default=True):
        OUTPUT_DIR.mkdir(exist_ok=True)
        _generate_pdf(new_profile)
        _generate_docx(new_profile)


@app.command()
def sync_linkedin(
    zip_path: str = typer.Argument(..., help="Path to your LinkedIn data export ZIP"),
):
    """Import a LinkedIn data export ZIP and merge into your profile."""
    from linkedin_sync import import_linkedin_zip
    profile = load_profile()
    updated = import_linkedin_zip(zip_path, profile)
    save_profile(updated)
    console.print("[green]OK[/] LinkedIn data merged into profile.yaml")

    if Confirm.ask("Regenerate resume now?", default=True):
        OUTPUT_DIR.mkdir(exist_ok=True)
        _generate_pdf(updated)
        _generate_docx(updated)


@app.command()
def preview():
    """Open the resume HTML preview in your browser."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    profile = load_profile()
    html = render_html(profile)
    html_path = OUTPUT_DIR / "resume_preview.html"
    html_path.write_text(html, encoding="utf-8")

    import webbrowser
    webbrowser.open(str(html_path.absolute()))
    console.print(f"[green]✓[/] Preview opened: [cyan]{html_path}[/]")


if __name__ == "__main__":
    app()
