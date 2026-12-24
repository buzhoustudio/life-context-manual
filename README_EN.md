# Life Context Manual (`life-context-manual`)

[🇨🇳 简体中文文档](README.md) · [💬 Three-Step Web Prompts (Chinese)](prompts/three-step-web-prompts.md) · [📖 Full Fictional Sample Output](examples/demo-su-qinghe.md)

![Agent Skill](https://img.shields.io/badge/Agent_Skill-Claude_Code_%7C_Codex_%7C_Cursor-365645)
![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B_Zero_Dependencies-8C6319)
![Privacy](https://img.shields.io/badge/Privacy-100%25_Local_Read--Only_Scripts-A65236)
![License](https://img.shields.io/badge/License-MIT-22211C)

> **Static personality quizzes only capture who you imagine yourself to be in the moment you fill out the form. Only the real traces you leave across years of living can reveal your underlying operating system—and teach you how to care for yourself.**

`life-context-manual` is an open-source **AI Agent Skill** (with companion **3-Step Web Chat Prompts**) built on a **Seven-Dimension Life Analysis Framework** integrating classical models from psychology, sociology, economics, and neuroscience.

Instead of flattering sycophancy or rigid daily habit-tracking checklists, it audits your multi-year personal records (notes, journals, chat exports, bookmarks, book/music reviews, sleep/health logs)—or conducts a **5-question behavioral interview** if you have no prior notes—requiring the AI to **cross-verify both positive evidence and counter-examples** before drawing conclusions. Finally, it compiles a two-volume report into a **zero-dependency, offline interactive Organic 3D Hardcover Book HTML reader**.

---

## 📖 What You Get

1. **Volume I · *Know Yourself***: Deep structural portrait covering personality traits & revealed preferences, Whole-Brain 4-character inner dynamics & Immunity to Change, effortless core talents vs. energy-draining "pseudo-strengths", life-long infinite game, mind-body rhythms, and three cross-era soul archetypes verified against primary biographies.
2. **Volume II · *Your Personal Care & Decision Guide***: A practical anchor featuring a 1-page Anchor HUD, 3-Year Odyssey Plan A/B/C simulation, creative guardrails, ACT cognitive defusion hooks, a Green/Yellow/Red Window of Tolerance state machine with a **"Legitimate Low-Battery Exemption Card"**, ideal habitat parameters, a `Working & Loving API` for partners/teammates, and a wax-sealed letter to yourself three years from now.
3. **Standalone Interactive Organic HTML Book** (`scripts/render_organic_html.py`): Unbleached linen aesthetic, 3D cloth-bound book header, smart honey-highlighter emphasis, Phosphor Duotone icons, three reading views (*By Volume / By Theme / Guide Only*), dark mode, font scaling, and print-to-PDF—validated via `scripts/validate_deliverables.py`.

![Organic 3D Hardcover Book Header Preview](assets/preview-01-book-header.jpg)

| Odyssey 3-Path Cards & Strategic Won't-Do List | Cinnabar Archetype Seals & Wax-Sealed Letter |
| :---: | :---: |
| ![Odyssey 3-Path Cards](assets/preview-02-visual-cards.jpg) | ![Archetype Seals & Letter](assets/preview-03-seals-letter.jpg) |

---

## 🛡️ Four Anti-Sycophancy & Anti-Cloning Guardrails

1. **Zero-Preset Anti-Cloning (Individualized Spectrum)**: Locks only the *7 classical observational lenses and book container*, never preset personality templates. Prohibits the model from projecting example traits or hallucinating unmentioned physiological/lifestyle patterns—every law, Odyssey main track, and biographical archetype must emerge natively from the user's own evidence.
2. **Clean-Room De-noising (`scripts/scan_life_context.py`)**: Pure Python 3.9+ standard-library local read-only scanner that deduplicates files, separates web clippings/quotes from lived actions, and quarantines old AI reports or MBTI labels (`OLD REPORT != PRIMARY EVIDENCE`).
3. **Survivorship Bias Calibration**: People often write 3–8× more words during periods of heartbreak, burnout, or career anxiety than during calm flow states. The scanner flags yearly density spikes so temporary distress is never misdiagnosed as lifelong personality.
4. **Mandatory Positive + Counter-Example Cross-Checking**: Every conclusion across all 7 dimensions must account for both supporting episodes and seemingly contradictory counter-examples.

---

## 🧭 Seven-Dimension Theoretical Framework

![Seven-Dimension Theoretical Overview](assets/seven-dimensions-overview.png)

1. **Core Traits & Revealed Choices**: Paul Samuelson's *Revealed Preference* (Economics) × Dan McAdams' *Three-Tier Personality* & *Big Five Facets* (Psychology) × Erving Goffman's *Dramaturgy: Front Stage vs. Back Stage* (Sociology).
2. **Mental Dynamics & Friction Switch**: Jill Bolte Taylor's *Whole Brain Living (4 Characters)* × Robert Kegan's *Immunity to Change*.
3. **Talent Engine vs. Pseudo-Strengths**: Jinpei Yagi's *Unconscious Core Talent* × Marcus Buckingham's *SIGN Model* × Stanford *Designing Your Life* Energy Audit.
4. **Life Thread & Major Decisions**: James P. Carse's *Finite and Infinite Games* × Satir Iceberg Value Hierarchy × Stanford *3-Year Odyssey Plan*.
5. **Mind-Body Rhythms & Anomaly Care**: Dan Siegel's *Window of Tolerance* × Lisa Feldman Barrett's *Body Budget* (spotting counter-intuitive stress/sleep signals from actual logs) × *ACT Defusion* & Legitimate Low-Battery Exemption Card.
6. **Ideal Habitat & Relationship Interface**: *Trait Activation Theory* × *Johari Window* × Attachment Secure Base & `Working & Loving API`.
7. **Cross-Era Archetypes & 3-Year Anchor**: Jungian Archetype Mirroring × Primary-Biography 6-Axis Falsification (stripping away job titles) × Narrative Letter to 3 Years Later.

---

## 🚀 Quickstart

### Option A: Local AI Agent Clients (Claude Code, Codex, Cursor, Windsurf, Antigravity)

1. **Install or Drag-and-Drop**:
   - **Drag-and-Drop**: Download & unzip `life-context-manual`, drag the folder into your AI client chat box alongside your personal notes folder.
   - **Skill Directory**: Copy `life-context-manual` into `~/.claude/skills/life-context-manual` (Claude Code), `~/.codex/skills/life-context-manual` (Codex), or `.agent/skills/life-context-manual` (Antigravity).
2. **Trigger Prompt**:
   - *With a personal context folder*:
     > `Use life-context-manual to analyze my selected personal context folder (quarantine old AI reports and cross-verify both positive and counter-examples across all 7 dimensions), then generate both volumes and compile the Organic 3D Book HTML.`
   - *Zero-notes 5-question interview mode*:
     > `I don't have an existing journal folder. Use life-context-manual in 5-question behavioral interview mode (ask me one concrete past-event question at a time), then generate my two-volume manual and Organic HTML reader.`

### Option B: Web / Mobile AI Chat (No Client Needed)

Open [`prompts/three-step-web-prompts.md`](prompts/three-step-web-prompts.md) and paste Steps 1 → 2 → 3 sequentially into ChatGPT, Claude.ai, Gemini, DeepSeek, or Kimi (Thinking mode recommended). If you have no files to upload, send Step 1 empty-handed and the AI will automatically switch to a 1-question-at-a-time interview.

---

## 🔒 Privacy & Scope Disclaimer

- All scripts in `scripts/` use **100% Python 3.9+ standard library**, **zero third-party packages**, **zero network calls**, and **strictly read-only** access to your personal directories.
- Before uploading personal text to any cloud LLM, remove sensitive identifiers (full legal name, phone numbers, ID numbers, passwords, third-party private info) and turn off "Improve the model / Model training" in your AI provider's privacy settings.
- **Non-Clinical Disclaimer**: This project is designed for structured self-reflection and personal life design. It is **not** a clinical psychological assessment, psychotherapy, or medical diagnosis.

## License

Released under the [MIT License](LICENSE).
