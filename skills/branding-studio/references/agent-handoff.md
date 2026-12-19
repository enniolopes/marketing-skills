# Agent handoff — the book's instructions for AI assistants

Load this reference when a brand book is produced, delivered or audited. The book is written for people; an AI assistant asked to make a piece reads a page badly: it skips tables, guesses values and draws the logo. So every book ships with one plain-text file, `llms.txt`, at the root of the served folder: what an assistant needs to produce a correct piece without opening the book.

## 1. A projection, never a second source

Every rule, value and file name in the file is in the book. The file has no rule of its own, and rule wording is copied from the book, not paraphrased. A gap found while writing or testing the file is repaired in the book first and projected afterwards; when the repair is a new rule, it is a brand decision and follows the same authority as any other (`client-loop.md`).

`scripts/book_checks.py` fails the package when the file states a hex colour, a CSS variable or a three-part version number that the book does not, or links to a file that does not exist. Write each variable alone in a code span and each colour as six-digit hex: the check does not compare `rgb()`, three-digit hex or two-part versions. It cannot decide the rest; §4 does.

## 2. Content, in this order

The format is the llms.txt convention. Read its current specification (llmstxt.org) before writing; do not reproduce it from memory, and do not copy it here.

1. **Title and summary.** The brand name; one sentence saying what the file is for; the book's version and date.
2. **What the assistant must not do.** Before any value: never draw, redraw or approximate the logo (use the files); never invent data, figures, people, quotes or claims; never fill a gap with a placeholder; when the file does not cover the piece, say what is missing and ask.
3. **Values to generate without opening the book.** Exact and named as the book names them: colours with role, value and variable name; the text and background pairs that are allowed; type families, sizes by role and fallbacks; logo files by variant, minimum sizes and clear space; the states of each graphic device; voice as writing decisions, forbidden words, date and number formats; per touchpoint, what a piece carries and what it does not.
4. **Links.** Files to download (logos, tokens, fonts, templates) and the book's sections by anchor, each with a note saying when to open it.

Write it in the readers' language. Keep it as short as the test in §4 allows: a value an assistant got wrong for lack of it belongs in the file; a value no piece needed stays behind a link. The file is enough on its own for the tested pieces; it does not send the assistant to a longer text for a value those pieces need.

## 3. How it reaches an assistant

No assistant fetches the file on its own; somebody hands it over. The delivery is therefore part of the deliverable:

- the book's head links it (`<link rel="describedby" href="llms.txt">`), which also makes it part of the package;
- the book tells its readers, where they start a piece, to give their assistant the file: its address when the book has a public one, the file itself as an attachment when it has none;
- when the brand lives in a code repository, that repository's agent-instructions file gets one line pointing to the file, never a copy.

It is one file handed over in three ways. Do not promise the owner that assistants or search engines will find it.

## 4. Test by generation

A file that reads well proves nothing; what it makes an assistant produce does.

1. Give an isolated reader (`judging.md`, §4) only the file and the downloadable files it links to: not the book, not a full-text copy of the book, not the project, no web. When the file gives public addresses, tell the reader where each one is in the folder.
2. Have it execute the assistant reader's tasks from `book.readers`; when the contract names no assistant reader, add one first (`brand-book.md`, §1). Between them the tasks cover a piece that carries the logo, a piece of text only and, when the brand lives on screens, a piece in code.
3. Have the reader also return its notes: each decision with the sentence of the file it rests on, each point where the file lacked what the piece needed and what the reader did, and each point where the file was ambiguous. The notes show the gaps a correct piece hides.
4. Check each piece against the book, not against the file, and classify each deviation, each gap and each ambiguity:
   - the book has it and the file does not: project it;
   - the book does not have it: repair the book first (§1), then project;
   - the file has it and the assistant ignored it: move it up, shorten it or state it as a prohibition.
5. Repeat with a fresh isolated reader after each change. Stop when a round produces no wrong value, no drawn logo, no invented fact and no missing required element; a round that changes only detail has converged (`SKILL.md`, Stopping).

Without an isolated context the maker runs the tasks in a cold pass and the report says so; the maker knows the book, so that pass finds little.

## 5. Maturity

`recommendation` (not written) → `concept` (written; `book_checks.py` passes) → `tested prototype` (the generation test passed, by an isolated reader, on the current version) → `final` (that, and the book it projects is final). "Tested with assistants" is said only of the version tested: a later change to a rule or a value in the book or in the file makes the test stale (`judging.md`, §4). The report lists the file as a touchpoint, with its maturity, the version tested and who ran the test.
