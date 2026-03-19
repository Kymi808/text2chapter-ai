# text2chapter-ai

Convert novels and web fiction into manhwa-style chapter breakdowns with AI-powered panel generation. Mimics the adaptation process used when web/light novels get turned into manhwa (Korean webcomics) — breaking narrative text into visual panel descriptions organized into chapters.

## What It Does

**Input:** Your novel text + structured metadata (characters, settings, themes, art style)

**Output:** Production-ready manhwa scripts with:
- Detailed panel descriptions (camera angles, composition, character poses/expressions)
- Dialogue bubbles and SFX placement
- Chapters of ~20 panels each, optimized for pacing and cliffhangers
- Multiple export formats (Markdown, JSON, plain-text script)

## How It Works

### 3-Stage AI Pipeline

```
┌──────────────┐     ┌───────────────────┐     ┌─────────────────────┐
│ Text Analysis │ ──▶ │ Panel Generation   │ ──▶ │ Chapter Partitioning │
│              │     │                   │     │                     │
│ Novel text   │     │ Story beats       │     │ Panels              │
│ ──▶ Scenes   │     │ ──▶ Visual panels │     │ ──▶ Chapters        │
│ ──▶ Beats    │     │ with full art     │     │ with titles, hooks, │
│              │     │ direction         │     │ cliffhangers        │
└──────────────┘     └───────────────────┘     └─────────────────────┘
```

**Stage 1 — Text Analysis:** Chunks your text, identifies story beats (action, dialogue, internal monologue, description, transitions, flashbacks, revelations), tags characters and emotional tone, rates narrative importance, and groups beats into scenes.

**Stage 2 — Panel Generation:** Converts each scene's beats into detailed visual panel descriptions. The AI decides beat-to-panel mapping (not 1:1 — high-importance beats get expanded into multiple panels, minor beats get compressed). Each panel includes camera angle, panel size, composition, character actions/expressions, dialogue bubbles, SFX, background, atmosphere, and artist notes.

**Stage 3 — Chapter Partitioning:** Uses a hybrid approach:
1. **Dynamic programming algorithm** scores every possible chapter boundary based on scene breaks, cliffhanger potential, pacing variety, and proximity to the target chapter size (~20 panels)
2. **AI refinement** generates chapter titles, summaries, opening hooks, and cliffhanger descriptions

### Panel Schema

Every generated panel includes:

| Field | Description |
|-------|-------------|
| `camera_angle` | wide_shot, medium_shot, close_up, extreme_close_up, birds_eye, worms_eye, over_shoulder, dutch_angle, pov |
| `panel_size` | full_page, half_page, third_page, quarter_page, strip, small, bleed |
| `composition` | Detailed visual description of the panel |
| `characters` | Character IDs visible in the panel |
| `character_actions` | What each character is physically doing |
| `expressions` | Facial expressions per character |
| `dialogue` | Speech/thought/shout/whisper/narration bubbles with speaker |
| `sfx` | Sound effects with style and position |
| `background` | Environment and setting details |
| `atmosphere` | Lighting, mood, visual effects |
| `motion_lines` | Whether to include speed/action lines |
| `focus_element` | What draws the reader's eye |
| `artist_notes` | Additional art direction |

## Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/text2chapter-ai.git
cd text2chapter-ai

# Install (Python 3.11+ required)
pip install -e .

# For development
pip install -e ".[dev]"
```

### Requirements
- Python 3.11+
- An Anthropic API key (Claude) — set via `ANTHROPIC_API_KEY` environment variable
- Optional: OpenAI API key for fallback provider

## Quick Start

### 1. Set your API key

```bash
export ANTHROPIC_API_KEY=your-key-here
```

### 2. Initialize a project

```bash
t2c init my-novel
cd my-novel
```

This creates a `.t2c/` workspace directory that stores all project state, intermediate results, and output.

### 3. Define your story metadata

Create a TOML file describing your characters, locations, world rules, and art style:

```toml
title = "My Novel"
author = "Author Name"
genre = ["fantasy", "action"]
themes = ["power", "sacrifice"]
synopsis = "A brief synopsis of your story."

[[characters]]
id = "hero"
name = "The Hero"
gender = "male"
age = "mid-20s"
appearance = "Tall, lean build with sharp features. Dark hair, piercing blue eyes."
personality = "Determined, strategic, initially insecure."
abilities = ["Swordsmanship", "Fire Magic"]
visual_notes = "Eyes glow orange when using fire magic."

[characters.relationships]
mentor = "trusted teacher"
rival = "childhood friend turned antagonist"

[[characters]]
id = "mentor"
name = "Master Chen"
gender = "male"
age = "elderly"
appearance = "Weathered face, long grey beard, traditional robes. Missing left hand."
personality = "Wise, patient, hiding a dark secret."

[[locations]]
id = "academy"
name = "The Academy"
description = "A sprawling campus of stone buildings on a mountainside. Cherry blossoms everywhere. Training grounds visible from every window."
visual_reference = "Traditional East Asian architecture meets magical academy."

[[locations]]
id = "dungeon"
name = "The Abyss Dungeon"
description = "A shifting labyrinth of dark stone corridors. Bioluminescent crystals provide dim blue lighting. The deeper you go, the more organic the walls become."

[[world_rules]]
name = "Mana System"
description = "All living things have mana. Hunters channel mana through their bodies to perform supernatural feats. Mana color indicates element affinity."
visual_manifestation = "Visible aura around characters when channeling. Color matches element: red=fire, blue=water, etc."

[art_style]
overall = "manhwa"
color_palette = "Dark and dramatic with high contrast. Warm tones for human scenes, cool blues for dungeons."
line_style = "Clean, detailed line art with heavy screen tones."
reference_works = ["Solo Leveling", "Tower of God"]
notes = "Vertical scroll format. Emphasis on dramatic splash panels for power reveals."
```

Import it:

```bash
t2c ingest metadata metadata.toml
```

### 4. Add your novel text

```bash
t2c ingest text chapter1.txt
t2c ingest text chapter2.txt          # Add more files
t2c ingest text chapter3.txt --append  # Or append to existing
```

### 5. Check the cost estimate

```bash
t2c estimate
```

```
                           Cost Estimate                           
┏━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━┳━━━━━━━━━━━┓
┃ Stage                ┃ Input Tokens ┃ Output Tokens ┃ Est. Cost ┃
┡━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━╇━━━━━━━━━━━┩
│ Text Analysis        │         4.5K │          2.4K │     $0.05 │
│ Panel Generation     │         6.0K │          4.5K │     $0.09 │
│ Chapter Partitioning │          500 │           200 │   $0.0045 │
├──────────────────────┼──────────────┼───────────────┼───────────┤
│ TOTAL                │        11.0K │          7.1K │     $0.14 │
└──────────────────────┴──────────────┴───────────────┴───────────┘
```

### 6. Process

```bash
t2c process                  # Run the full pipeline
t2c process --budget 5.00    # Set a cost limit
t2c process --resume         # Resume after interruption
```

### 7. Export

```bash
t2c export --format markdown  # Human-readable scripts
t2c export --format json      # Machine-readable
t2c export --format pdf       # Plain-text script format
t2c export --chapters 1-5     # Export specific chapters
t2c export --output ./output  # Custom output directory
```

### 8. Check status anytime

```bash
t2c status
```

```
╭─────────────────────────────── Project Status ───────────────────────────────╮
│ Project: my-novel                                                            │
│ Status: complete                                                             │
│ Source files: 3                                                               │
│ API calls: 12                                                                │
│ Total cost: $0.1847                                                          │
╰──────────────────────────────────────────────────────────────────────────────╯
      Pipeline Artifacts      
┏━━━━━━━━━━┳━━━━━━━┳━━━━━━━━┓
┃ Artifact ┃ Count ┃ Status ┃
┡━━━━━━━━━━╇━━━━━━━╇━━━━━━━━┩
│ Scenes   │     8 │ Ready  │
│ Panels   │    62 │ Ready  │
│ Chapters │     3 │ Ready  │
└──────────┴───────┴────────┘
```

## CLI Reference

| Command | Description |
|---------|-------------|
| `t2c init <name>` | Create a new project workspace |
| `t2c ingest metadata <file>` | Import story metadata from TOML or JSON |
| `t2c ingest text <file> [--append]` | Import novel text |
| `t2c estimate` | Show token usage and cost estimate |
| `t2c process [--budget N] [--resume]` | Run the AI pipeline |
| `t2c status` | Show current project state |
| `t2c export [--format md\|json\|pdf] [--chapters N-M]` | Export chapter scripts |

## Example Output

Here's what a generated panel looks like in Markdown export:

```markdown
### Panel 7 — Half Page | Close Up

**Composition:** Jin-Woo's face fills the panel, eyes wide with shock. Translucent 
blue system text floats in the air before him, casting a faint glow on his features. 
The hospital corridor behind him is blurred, emphasizing the surreal moment.

**Characters:**
- `jin-woo` — frozen mid-step, phone forgotten in lowered hand (expression: shock, disbelief)

**Dialogue:**
- **jin-woo** [thought]: "What the hell is this?"

**SFX:** **VWOOM** (low resonant hum, stylized translucent letters)

> Background: Hospital corridor, blurred  
> Atmosphere: Reality seems to warp around the floating text — subtle distortion lines  
> Focus: The system notification text, glowing blue  
> Artist notes: This is the first system appearance — make it visually distinct and memorable
```

## Configuration

### Environment Variables

| Variable | Description |
|----------|-------------|
| `ANTHROPIC_API_KEY` | Your Anthropic API key (required) |
| `OPENAI_API_KEY` | OpenAI API key (optional, for fallback) |
| `T2C_LOG_LEVEL` | Logging level: DEBUG, INFO, WARNING, ERROR |
| `T2C_AI_PROVIDER` | AI provider: `claude` (default) or `openai` |
| `T2C_MAX_BUDGET_USD` | Maximum budget in USD |

### Project Config

Each project can override defaults in `.t2c/config.toml`:

```toml
[ai]
provider = "claude"
claude_model_analysis = "claude-sonnet-4-20250514"
claude_model_generation = "claude-sonnet-4-20250514"

[pipeline]
target_panels_per_chapter = 20
min_panels_per_chapter = 12
max_panels_per_chapter = 28
text_chunk_size = 3000

[cost]
max_budget_usd = 10.0

[output]
default_export_format = "markdown"
```

## Production Features

### Checkpointing & Resume
The pipeline saves progress after each scene is processed. If interrupted (Ctrl+C, budget exceeded, API error), resume exactly where you left off:
```bash
t2c process --resume
```

### Budget Guard
Before each API call, the system estimates cost. If cumulative spending would exceed your budget, it saves a checkpoint and stops — no surprise bills.

### Retry & Fallback
- Exponential backoff with jitter on rate limits (429) and server errors (500/502/503)
- Optional OpenAI fallback if Claude is persistently unavailable
- Structured output validation with automatic retry on malformed responses

### Graceful Interruption
Ctrl+C triggers a clean shutdown: the current API call finishes, progress is saved, and you get instructions for resuming.

## Project Structure

```
src/text2chapter/
├── cli/              # Typer CLI with Rich terminal UI
│   ├── app.py        # Main CLI entry point
│   └── commands/     # init, ingest, process, estimate, status, export
├── config/           # Pydantic Settings with layered config resolution
├── models/           # Pydantic v2 data models
│   ├── story.py      # Character, Location, WorldRule, ArtStyle, StoryMetadata
│   ├── text.py       # StoryBeat, Scene, BeatType
│   ├── panel.py      # Panel, CameraAngle, PanelSize, DialogueBubble, SFX
│   ├── chapter.py    # Chapter, Manuscript
│   └── project.py    # ProjectState, Checkpoint, CostTracker
├── pipeline/         # 3-stage processing pipeline
│   ├── orchestrator.py          # Stage coordination, budget, signals
│   ├── context.py               # Shared pipeline state
│   └── stages/
│       ├── text_analysis.py     # Text → Scenes/Beats
│       ├── panel_generation.py  # Beats → Panels
│       └── chapter_partition.py # Panels → Chapters (DP + AI)
├── ai/               # AI provider abstraction
│   ├── claude.py     # Claude/Anthropic (primary)
│   ├── openai_provider.py  # OpenAI (fallback)
│   ├── prompts/      # Prompt templates per stage
│   ├── retry.py      # Exponential backoff + fallback
│   └── token_counter.py
├── export/           # JSON, Markdown, PDF/TXT exporters
├── storage/          # .t2c/ workspace and checkpoint management
└── utils/            # Text chunking, logging
```

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run tests with verbose output
pytest -v

# Lint
ruff check src/ tests/
```

### Test Coverage
- **Models**: Serialization, validation, constraints, fixture loading
- **Text utilities**: Chunking, normalization, overlap handling
- **Chapter partition DP**: Optimal breaks, scene boundary preference, size constraints
- **Exporters**: JSON and Markdown output verification
- **Token counter**: Cost estimation, formatting

## License

MIT
