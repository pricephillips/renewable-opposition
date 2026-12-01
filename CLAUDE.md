# renewable-opposition: session rules

## Communicating clearly

Write every message for an intelligent reader who has little context. The same rule is in every Hawthorn Intelligence repository. It covers all text a session writes for a person to read: chat replies, status lines and questions, end-of-pass reports, pull request bodies, commit messages, comments on issues and pull requests, routine reports, and the reports helper agents hand back.

- The reader has not seen the tool calls, the reasoning or the files the session opened, and may be switching in from other work. Make each message self-contained: the reader should understand it without looking for other context.
- Put the key points in the first few sentences. Order the sentences so that each one makes sense from what came before it (progressive disclosure). Do not use a reference or an idea in line 1 that will not make sense until line 12.
- Use plain words and clear, full sentences. Do not use a term or abbreviation made up during the work; say what the thing is in words any reader would understand.
- Write mostly in the style of ASD-STE100 Simplified Technical English: short sentences, one idea per sentence, active voice, and the same word for the same thing every time.
- Use a paragraph of flowing prose where ideas connect. Keep bullets for lists of separate items.
- Be concise. Leave out details the reader does not need unless they ask, but keep the key context.

The other writing rules still apply to the text they cover, and they win where they differ: the humanizer pass (below), the house style in `.claude/agents/copy-editor.md` and the review rules in `docs/AGENT_REVIEW.md`. Client-facing and public copy keeps its own rules, which already ask for plain language.

## Modularity and replicability

Design every change to keep two properties of the platform, without being asked. The same rule is in every Hawthorn Intelligence repository. Price asked for it on 2026-11-12. The staff admin page's "Modularity and replicability" tab (hawthorn-portal `web/public/js/admin.js`, `drawDesign`) describes both properties and lists the kinds of part.

- Modularity: one part is added or changed without editing the others. Before writing code, name the kind of part the change adds (an intake source: its entry in `config/sources.yaml` and its extractor in `scripts/extractors/`; a county or state variable: one manifest; a data layer: its entry in `config/layers.json`; a pipeline script with its test under `tests/`) and add it the way the existing ones of that kind were added.
- Keep each shared rule in one place, and import it from there: the shared helpers in `scripts/common.py`, the variable format in `scripts/variable_core.py`, the basemap in `basemap.js`, and the outcome ladder shared with data-centers. Never copy a module from another repository: share a format and pin it, as `config/variable_format.lock` pins `scripts/variable_core.py` with data-centers. The cost model (`scripts/cost_ledger.py`) runs on the shared cost core, `scripts/cost_core.py`, pinned by `config/cost_format.lock` (2026-11-30).
- Replicability: the work can be made again for another state, county or technology without new code, and the same inputs give the same output. Keep places and technologies in configuration, never in code paths, name no client, and stamp each output with what made it.
- When a change cannot follow its kind's path, say why in one sentence in the pull request body.
- When a change adds a new kind of part or a building block a client could use, the tab needs a row: open a hawthorn-portal pull request that edits `DESIGN_PARTS`, `DESIGN_BLOCKS` or `DESIGN_EXAMPLES` in `web/public/js/admin.js`, or, when the session cannot reach hawthorn-portal, say in this pull request's body which row the tab needs. One more instance of a kind already listed (one more source, one more variable) needs no row.

## Written text: the humanizer pass

Every piece of prose a session writes that a client, Price or the public could read gets a humanizer pass before it is sent, committed or published: invoke the `humanizer` skill (`/humanizer`) on it. The same rule is in every Hawthorn Intelligence repository. It covers:

- Reports: client reports, case studies, location reports, briefs, scorecards, updates, and written reports for Price.
- End-of-pass reports: the closing reply that ends a pass or a session's work (files changed, commands, PR links, decisions for Price).
- Pull request bodies and commit messages.
- Client-facing and public copy: page text, email templates and subjects, alert wording, analyst notes, chart titles and captions, and READMEs and docs that someone outside Hawthorn could read. In this repository: `README.md`, `docs/` pages and the county-check pass notes in `docs/county_checks/`, briefs under `deliverables/`, the page strings in `index.html`, `dashboard.html`, `renewable-opposition-map.html`, `map-audit.html`, `national-dashboard.html` and `national-dashboard.js`, and the county report wording in `config/county_report.json`.
- Free-text fields a reader sees in hand-drafted data rows (summaries, descriptions, notes), including rows a helper agent drafted. Helper agents cannot run skills, so the session that commits the rows runs the pass.

The pass changes wording only:

- Prose only. Leave tables, headings, quoted text (a client's own framework or rubric wording, quotes from sources), numbers, dates, FIPS codes, outcome codes and their display labels, defined labels and term names, and URLs untouched. In code, templates and config, change only the human-readable strings; tags, keys, ids and placeholders (`{{ name }}`, `${x}`, `%s`) stay exactly as they are.
- Nothing new. No new claims, opinions, first person or flourishes, and nothing causal. Keep the text's own register (plain third person in client reports) and every defined-term parenthetical. The house style in `.claude/agents/copy-editor.md` and the review rules in `docs/AGENT_REVIEW.md` win over the pass: run the pass on a draft first, then hand it to `copy-editor` as usual.
- New and changed text only. The pass is not a sweep of text already in the repository.
- When no voice fingerprint, overrides file or voice sample is found (the usual case in a cloud session), run at the skill's default strength, say so in its pre-flight line, and carry on without asking.
- Check that no number, URL or outcome code changed. Before the pass, copy the text to the scratchpad as `before.md` (for strings in a file, copy the file); after it, run this on the pair, with `report.md` standing for the edited text or file. It must print nothing, and anything it prints goes back as it was:
  `diff <(grep -oE 'https?://[^ )>]+|[0-9]+([.,][0-9]+)*|advanced_confirmed|restricted_conditional|blocked_confirmed|pending' before.md | sort) <(grep -oE 'https?://[^ )>]+|[0-9]+([.,][0-9]+)*|advanced_confirmed|restricted_conditional|blocked_confirmed|pending' report.md | sort)`

By kind:

- End-of-pass reports: write the draft to the scratchpad as `report.md`, run the pass and the check, then send the result as the reply. Commands, code blocks, file paths and PR links stay exactly as written.
- Pull request bodies: write the body to the scratchpad as `report.md`, run the pass and the check, then open the pull request from that file (`gh api repos/{owner}/{repo}/pulls -f head=<branch> -f base=main -f title="<title>" -F body=@report.md`, or paste the file's text into the GitHub tool's body). The same goes for a body edited later.
- Commit messages: write the message to the scratchpad as `report.md`, run the pass and the check, then commit with `git commit -F report.md`. Keep the subject line short, and keep the trailer lines (`Co-Authored-By:`, `Claude-Session:`) exactly as written.
- Page copy, templates and data text: run the pass on the changed strings before the commit, then the repository's usual checks. If a test asserts the old wording, update the test in the same change.
- Client reports: then run the wording checks on the humanized text (Vale and the em-dash pre-commit hook), and build any Word or PDF file from it.

Not covered: text a script writes at run time (humanize the template it is filled from instead), helper agent reports, other chat replies (answers, status lines, questions; Communicating clearly, above, still covers both), code itself (identifiers, developer comments), and data values that are not prose. If the skill is not available in the session, tell Price in one line; never skip it silently.

## Security plugins

The same rule is in every Hawthorn Intelligence repository. Price asked for Anthropic's security plugins on 2026-12-01. `.claude/settings.json` enables two of them from Anthropic's official marketplace (`claude-plugins-official`) and sets their switches in its `env` block.

- `security-guidance` runs by itself. When an edit adds a known risky pattern (for example `yaml.load`, `pickle.load`, raw `innerHTML` or a hard-coded key), it warns at once, at no cost. On each `git commit` that changes code, a reviewer agent reads the change and the files around it for flaws such as injection, path traversal, server-side request forgery or a leaked secret. CSV and Markdown files are not reviewed. The settings keep it lean: the review at the end of every turn is off (`ENABLE_STOP_REVIEW=0`), commit reviews run on Sonnet (`SG_AGENTIC_MODEL=sonnet`), and a session runs at most 6 an hour (`MAX_COMMIT_REVIEWS_PER_HOUR=6`).
- `claude-security` runs only when asked. `/claude-security` scans a branch's changes or the whole repository with a team of agents, and `/claude-security:threat-model` writes a threat model. A whole-repository scan can take hours and spend a lot of Claude usage, so start one only when Price asks. Its suggestion to scan after each push is off (`CLAUDE_SECURITY_SCAN_TIP=off`).

When a finding is real, fix it on the same branch before the push. When a finding is wrong, add a one-line code comment that says why the line is safe; the reviewer reads it. Never describe an unfixed flaw in a pull request body, issue or commit message, because renewable-opposition is public and a description there discloses it. Before a pull request that changes sign-in, access control, secrets handling or a workflow file, run the built-in `/security-review` on the branch. Neither plugin runs in GitHub Actions: the `claude-security` GitHub Action is not set up, because it bills a separate Claude API key on every pull request. `SECURITY_GUIDANCE_DISABLE=1` turns `security-guidance` off for one session.
