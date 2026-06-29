# Resume Engine

AI-powered resume generator that keeps your resume always up to date.

## What it does

- Generates professional **PDF** and **DOCX** resumes from a single `profile.yaml` file
- **Desktop GUI** — double-click to open, buttons to generate and preview
- **Chat with Claude AI** — describe what's new and it updates your resume automatically
- **LinkedIn sync** — import your LinkedIn data export and merge it into your profile
- **Skill icons** — auto-downloads logos for tools and technologies
- **2-page layout** — resume on page 1, projects portfolio on page 2

## Setup

```bash
pip install -r requirements.txt
playwright install chromium
```

Copy `.env.example` to `.env` and add your [Anthropic API key](https://console.anthropic.com).

## Usage

```bash
# Open the desktop app
python app.pyw

# Or use the CLI
python resume.py generate          # Generate PDF + DOCX
python resume.py update            # Chat with Claude to update
python resume.py preview           # Preview in browser
python resume.py sync-linkedin path/to/export.zip
```

## How to get your LinkedIn export

1. LinkedIn → Settings → Data Privacy → Get a copy of your data
2. Select: Profile, Positions, Education, Skills, Certifications
3. Download the ZIP and run `python resume.py sync-linkedin`

## Stack

- Python · Playwright · Jinja2 · python-docx · Tkinter · Anthropic Claude API · PyYAML
