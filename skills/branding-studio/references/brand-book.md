# Brand book — a working document for the people who execute

Use when guidelines, a brand book or an equivalent handoff is a deliverable. Build it after the identity has survived the declared touchpoints.

The brand book is a working document, written by the organization for the people who execute, that compiles the brand system as built and tested, so that a person who did not take part in the project makes correct work without asking anyone. It is worth exactly what its worst element is worth.

It is not a sales piece, not a presentation and not a landing page; it is still an application of the brand, seen by whoever executes and by whoever decides. The brand appears in it through the system applied to the document and through the pieces shown, never through the prose.

## 1. Before the book starts

Do not start the book until all of these exist:

1. the system has survived the declared touchpoints and the admitted renders are listed in the operator report;
2. the direction criteria, as sharpened in COMMIT DIRECTION;
3. `book.readers` in the contract (`spec-schema.md`): two to five readers, each with a role, a language and two to six tasks written as verb + object + situation ("send the logo to the printer", "write the late-invoice notice"). The owner is always a reader. When no tasks exist, propose the default readers below to the owner through `client-loop.md` and have them confirm;
4. the masters, the tokens, the font files and, when verbal identity is in scope, real copy.

Default readers for a small business: the owner; whoever makes pieces (a designer or a freelancer); whoever produces them (a printer, a developer); whoever writes messages; and an AI assistant asked to make a piece. The assistant's tasks are generation tasks that between them cover a piece carrying the logo, a piece of text only and, when the brand lives on screens, a piece in code ("generate the event invitation", "write the late-invoice notice", "build the sign-in screen"), and what it reads is the assistant instructions, not the book (`agent-handoff.md`).

## 2. Structure

This order is the default; a book departs from it only where its readers' tasks read better in another order. A section exists only when a reader task needs it; no section exists to complete the list.

| # | Section | Content | Mode |
|---|---|---|---|
| 0 | Cover | Brand name, "Brand manual", version, date, whom to ask. Nothing else. | — |
| 1 | Contents | Anchors. Titles are written as tasks ("Use the logo", "Choose the colors"). | lookup |
| 2 | Start here | The first piece in ten minutes: the most frequent reader task, in steps, with its files and the finished example. No explanation. | do |
| 3 | The brand on one page | At most 150 words: what the company does, for whom, what the brand must make people perceive (the direction criteria in plain words), the trait that makes it recognizable. | explain |
| 4 | Elements | One section per element the tasks need, in this order: the name and how to write it; the logo; colors; typography; images and illustration; composition; motion. Each in the unit of §3. | do, lookup |
| 5 | Voice and messages | Only when verbal identity is in scope: principles written as writing decisions, tone by moment, examples per verbal touchpoint, right and wrong with real copy. | do, lookup |
| 6 | Applications | One page per declared touchpoint: the admitted render, dimensions, files, production notes, and the mark "Rule" or "Room" when the book uses marks. | do, lookup |
| 7 | Files | A table: file, what it is for, format, where it goes. Every file downloadable from the folder. | lookup |
| 8 | When the rule does not cover it | Whom to ask, how to propose a change, what never to do without asking. | do |
| 9 | Version | Version, date, what changed in this version in at most five lines. | lookup |

**One home per rule.** Each rule and each value is stated in one section; every other place that needs it links there. A rule stated twice becomes two rules at the first edit.

**A section opens with its use.** Under the title, at most two sentences saying what the section holds or what the reader does with it ("Four colours, each with one function, in this proportion."). An opener never qualifies the brand.

Forbidden anywhere in the book: a marketing hero (a claim, slogan or campaign image), a manifesto, an opening slogan, a list of personality adjectives, an archetype, "our values" without a decision attached, a section without a task, an invented reader, a render below the floor, and process vocabulary (contract, schema, thesis, signature, maturity, route, evidence, open questions, prompts).

## 3. The section unit

Every section in Elements, Voice and Applications has the same parts, in this order; Mark and Why appear only under their condition:

1. **Title as a task.**
2. **Mark**, when the book has both kinds of section: "Rule" (fixed; changes only with a new version) or "Room" (varies within what the section says). A book that marks one section marks all.
3. **Why**, when the reason changes what a reader does at the edge of the rule: one sentence. The only explanation allowed in the section.
4. **Rules:** one per sentence, in the imperative or as a verbless statement of the value (§4), condition before action; "must" for the non-negotiable, "may" for the permitted. Never "avoid", "try to", "ideally", "whenever possible".
5. **Values:** a table with the numbers reproduction depends on (hex, CMYK, minimum sizes, margins, weights, file names). Where reproduction does not depend on a number, there is no number.
6. **Right and wrong:** at least one pair. Visual pairs in `figure` with the caption "Right:" or "Wrong:" and the reason in one sentence; verbal pairs in `blockquote` with the same captions.
7. **Files:** the ones the task uses, linked to the folder.
8. **When it does not cover:** one sentence, whom to ask.

A section without a right-and-wrong pair is not ready.

## 4. Writing rules

Instructions:
- Write in the readers' language (`book.readers.language`). A rule needs no subject; where the organization names itself it is "we" ("our logo").
- State each rule in the imperative or as a verbless sentence that gives the value ("Plain background.", "Two fields."). Either way the reader knows what to do from that sentence alone. One rule per sentence. At most twenty words per sentence.
- Give values and file names instead of qualifiers: "leave a 24 px margin", not "leave generous breathing room".
- Define a technical term the first time or replace it with the common word.
- Titles predict content. No title is a question.

Forbidden in instructions:
- adjectives of quality or emotion: unique, innovative, elegant, sophisticated, powerful, human, authentic, modern, premium, inspiring, and their equivalents;
- metaphor ("the brand breathes"), personification, rhetorical questions, exclamation marks, slogans, "we believe", "our essence", "journey", "DNA";
- vague permission: "you can", "feel free";
- explanation outside "Why" and section 3;
- any sentence that describes the brand instead of saying what to do.

Examples of brand copy:
- in the audience's language (`strategy.audience.language`), in the brand's voice, always inside `figure`, `blockquote`, `code`, `pre` or `samp`. This is how a reader and `scripts/book_checks.py` tell an instruction from an example.

## 5. Form and expression

- One HTML file at the root of the served folder; assets, fonts and downloadable files in the folder; CSS in the file; no scripts; no external requests; `<html lang>` set to the readers' language.
- A document page: one reading column for instructions, with plates free to span the page; contents fixed at the side on wide screens and at the top on narrow ones; disclosure with `details`/`summary`; an anchor on every section; a print stylesheet that starts each section on a new page and shows every value without truncation.
- The brand enters through the system applied to the page, the pieces shown at useful size, and the precision of the document. Forbidden is function, not form: no slogan, no manifesto, no scroll effect, no image or block that neither shows an element of the system nor serves a task. Each Elements section opens with a **plate**: the element itself at full force (the symbol at scale, colour in its proportions, type as image), full width when the element needs it. The cover is an application of the brand carrying the cover content of §2.

A familiar documentation pattern is accepted when a reader task needs its function; its form comes from the system. Do not ban navigation because generic navigation looks generic.

## 6. Production

1. **Sources.** Compile from the built truth: masters, tokens, admitted renders, real copy. The contract checks the book; it does not generate it.
2. **Prototype.** "Start here", one Elements section, one Applications page and the Files table, with real content. Render on a phone, on a desktop and in print. Judge the prototype for force beside the bar before transfer (`identity-craft.md` §2); a prototype that transfers but does not hold beside the bar is not scaled. When the document's expression is open, explore it in the generator's exploration regime first. Give an isolated context only the prototype and have it execute two reader tasks by producing the piece. Repair structure, register and navigation. Only then scale.
3. **Scale.** The remaining sections in the same unit.
4. **Assistant instructions.** Written from the finished book and tested by generation (`agent-handoff.md`).
5. **Judge** (§7). 6. **Deliver** (§8).

## 7. Judging, in this order

1. **Checks.** `scripts/book_checks.py <folder> <contract>` passes or carries a justified exception. It decides package shape only: no scripts or external requests, self-containment, resolvable relative references, alt text, orphan files, print stylesheet, contract and report kept out of the folder, and assistant instructions that state no hex colour, CSS variable or three-part version number the book lacks. It warns on a missing `lang`, an empty `alt`, missing assistant instructions, on contract colours the book never states, and in instruction text on flag words, exclamation marks, sentences over twenty words and markers of data still owed. Every warning is fixed or kept in the report with its reason; a warning nobody answered is a judging failure. It says nothing about transfer or expression.
2. **Measured delivery.** Measure the render; do not estimate it from a capture. At phone, tablet and desktop widths nothing scrolls sideways. In print no value is truncated, no section starts mid-page and no page is nearly empty.
3. **Integrity.** Every value is stated once and equals its source; no two rules contradict; every render is the admitted one; every file in the table exists and opens.
4. **Text.** An isolated reader receives the instruction text by section (`scripts/book_checks.py <folder> --text`) and §2 to §4 of this reference, and returns each sentence that breaks them, each rule stated in two places, in the same or other words, and each pair of rules that contradict, then names the five gravest (`judging.md`, §3). The check does not look for repeated rules; this step does. The reader also lists what in the extract is extraction noise (a label glued to a sentence, a flattened table), so that noise is not judged as prose. Captures do not show prose; this step is not replaced by looking at pages.
5. **Transfer.** An isolated context receives only the book and each reader's tasks and executes them by producing the piece, never by answering questions about the book; each task comes back as done or blocked, with the sentence or the absence that blocked it, and each piece is checked against the system. Without an isolated context, the maker executes them in a cold pass and the report says so.
6. **Assistant instructions.** The generation test of `agent-handoff.md` §4, on the current version.
7. **Worst element**, searched in this order of severity: a rule that leads a reader to do wrong work; a value, a file or a section a task needs and that is missing; a render below the bar; a sentence that breaks §4. Raise it to the floor or remove it; repeat until none remains. A removal becomes a named gap in the report. The floor has two sides: nothing below it is shown, and nothing a task needs is missing.
8. **Expression.** The craft of the document, judged by `judging.md` against the bar, as a document, not as a campaign, by the strongest available judge (`judging.md` §4).
9. **Owner.** Before publication the owner answers the closing checkpoint; at delivery the owner executes one reader task using only the book (`client-loop.md`).

The book's maturity is the lowest of these steps, and `final` requires all of them on the current version: a step judged on an earlier version counts only if no rule, value or instruction text changed since (`judging.md`, §4).

## 8. Delivery

Deliver the book, its assistant instructions and the folder. Deliver the contract separately as an operating file. In the operator report: the readers and their tasks; the result of each task in the transfer test and in the generation test, with the version each ran on; the warnings kept; the worst element found in each round and what was done; the sections left out and why; who judged; the maturity. None of this inside the book.
