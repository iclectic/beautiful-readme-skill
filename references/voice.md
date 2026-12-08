# Voice

The design gets a visitor to read the first line. The words decide whether they install. This file is how to write them.

A README has about five seconds. In that time the reader wants three answers: what is this, is it for me, how do I try it. Everything above the first `##` exists to answer the first two. The quickstart answers the third.

## The three lines that matter

### Tagline

The line inside the hero. Five to eight words, 44 characters or fewer, ending with a period. It says what the project does, with a verb.

| Weak | Why | Better |
| --- | --- | --- |
| The best logging tool | A claim nobody can check | Keep the log lines that matter. |
| A Python library | Says the type and not the job | Format durations, and parse them back. |
| Blazing fast, modern, simple | Three adjectives and no noun | Resize images from the command line. |
| Next-generation developer experience platform | Could describe anything | Preview every pull request on its own URL. |

Start from the manifest `description`. If it is already a clear clause, use it and only trim it.

### One-liner

The sentence under the hero, at body size. It adds what the tagline left out: who it is for, what goes in and what comes out, or the one constraint that makes the project different. It does not repeat the tagline in other words.

A shape that works: *name* + verb + object + the difference.

> logsift prints the lines of a log file that contain a substring, and keeps reading as the file grows. One binary, no dependencies.

Both halves are checkable. "No dependencies" is true because `Cargo.toml` has an empty `[dependencies]` table. If you cannot point at the file that makes a phrase true, cut the phrase.

### Feature cells

A bold label of two to four words, then one sentence that says what the reader gets and how the project does it.

| Weak | Better |
| --- | --- |
| **Fast**. Blazing fast performance. | **No dependencies**. One binary, built from the standard library. |
| **Easy to use**. Simple and intuitive API. | **Two functions**. `format_duration` and `parse_duration`, and each reverses the other. |
| **Configurable**. Highly customizable. | **Optional config**. A `.logsift.toml` in the working directory sets the default pattern. |

A feature is something the code does. "Open source", "well tested", and "actively maintained" are not features. Leave them to the license section, the CI badge, and the commit history.

## Evidence, not adjectives

Each of these words asserts something the README cannot show. Replace the word with the fact behind it, or delete the sentence.

| Do not write | Write, if you can point at it |
| --- | --- |
| blazing fast, lightning fast, performant | The measurement and how to reproduce it. No measurement in the repo: nothing. |
| lightweight, minimal | "No dependencies", "one 300-line file", the unpacked size |
| simple, easy, intuitive | The example. If it is three lines, the reader sees that it is simple. |
| powerful, robust, flexible | What it can do that the reader did not expect |
| production-ready, battle-tested, enterprise-grade | Nothing. The README cannot verify it. |
| used by thousands, trusted by teams | Nothing, unless the repo names them. |
| seamless, effortless, just works | The steps, so the reader can count them |
| modern, next-generation, cutting-edge | The version requirement |
| the best, the fastest, the only | Nothing |

`scripts/lint_readme.py` warns on the ones that are never evidence ("blazing fast", "seamless", "powerful", "battle-tested", and the like). A warning means: find the evidence or cut the word. Words such as "simple" and "lightweight" are left to your judgment, because they are sometimes the plain truth.

## Sentences

- Second person, present tense, active voice. "Run `logsift app.log`", not "The tool can be run by the user".
- Lead with the result. "Print matching lines" before the flags that do it.
- One instruction per sentence when the reader is following along.
- Name things the way the code names them. If the flag is `--contains`, the prose says "contains", not "filter" or "search".
- Do not thank the reader, welcome them, or announce a section ("In this section we will"). The heading did that.
- No exclamation marks.
- Write the README in the language of the existing README and docs. If they are in Japanese, so is the new one. Section names in this skill are English defaults.

## Code examples

The example is the pitch for most developer tools. Readers skip the prose and read the first code block.

- The first block is something the reader can paste and run, with nothing to edit.
- Show the output when there is any. A command with its real output is more convincing than a paragraph. Run the command, or copy the output from the repo's tests or docs. Do not write output from memory.
- No `$` prompt in a block the reader copies. GitHub's copy button takes the whole block.
- Use the project's real names and realistic values: `app.log` and `ERROR`, not `foo` and `bar`.
- One path. Do not show npm, yarn, pnpm, and bun for the same step unless the repo has more than one lockfile.

## Headings

Short nouns the reader scans for: `Install`, `Quick start`, `Usage`, `Config`, `Contributing`, `License`. A clever heading costs the reader a second and gains nothing. Keep the same names across projects, so a reader who has seen one of these READMEs can navigate the next.

## What to leave out

- History. How the project came to be belongs in a blog post.
- A table of contents for a README shorter than about 200 lines. GitHub builds an outline from the headings and shows it in the file header.
- Promises. "Coming soon" and "planned" are not documentation. A roadmap section exists only when the repo has a roadmap file.
- Apologies and disclaimers: "This is just a small project", "I'm new to Rust". They tell the reader not to rely on the code.
- A sentence the reader would not miss. Read each paragraph and ask what breaks if it is deleted. If nothing breaks, delete it.

## When an old README exists

Keep what was true and useful: examples that match the code, configuration notes, links, credits, and the author's own explanation of why the project exists. Keep the author's terms for things.

Remove what the repository cannot support: user counts, speed claims, badges with no source, a "TODO" list that was never done.

When you remove a claim, tell the user in the conversation, in one list, so they can restore anything they can back up. Do not silently delete an author's sentence and do not leave a note about it in the README.
