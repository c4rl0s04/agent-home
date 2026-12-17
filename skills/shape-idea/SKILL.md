---
name: shape-idea
description: Shape a project idea through conversation until its idea note is ready for a kickoff - problem, users, existing alternatives, first useful version, scope, constraints, domain concepts, decisions and open questions. Works the same in Claude Code and Codex. Use when the user wants to think through, brainstorm, shape, refine or stress-test a project idea before starting it, or when start-project finds that the idea is not ready.
---

# Shape an idea

Goal: an idea note `ideas/<idea>.md` in the owner's notes repository (a folder with `ideas/` and `projects/`, kept private) whose "Ready to start" section is complete, so `start-project` can write the brief, relevant domain context, the first ADRs and the first product decisions from it. This is a conversation, not a deliverable: think with the owner, be opinionated, and push back.

## Steps

1. **Find or create the note.** Use the notes repository: the current folder if it has `ideas/`, otherwise ask where it is. If the idea has a note, read it and add the "Ready to start" section from [templates/idea.md](templates/idea.md) if it is missing; add the Domain concepts item from the template if an older note lacks it. If not, copy the template to `ideas/<kebab-case-name>.md` and add a row to the table in `ideas/README.md`. Set the status to "Shaping" with today's date. Tell the owner which items already have an answer.
2. **Frame.** Ask what triggered the idea, what the owner already knows, and whether it is a personal or a university project (a university brief is the source of truth for its requirements).
3. **Work through the open items, one question per message,** in this order: Problem, Users, What exists already, First useful version, Out of scope, Constraints, Domain concepts (when relevant), Decisions taken. When it helps, offer two or three options with your recommendation instead of an open question. Do not accept a vague answer: ask who exactly, why, and what happens if nothing is built.
4. **Shape the domain where it matters.** Ask what the core concepts mean in the owner's language, how they relate, and what rules must always hold. Resolve confusing synonyms, distinctions and important boundaries through concrete examples. Keep a short domain section in the note; label unconfirmed meanings and rules as open questions. For a trivial technical tool, record that no distinct domain vocabulary is needed. Do not select aggregates, layers or services here just to satisfy DDD; design choices belong in the project plan.
5. **Save as you go.** After each item is settled, update the note: short facts in the owner's terms, each decision with its reason, unverified facts marked as such. The owner can stop at any time and resume later from the note.
6. **Check readiness.** The idea is ready when every item has an answer and no open question (including an unresolved domain ambiguity that affects behavior) blocks the first version. Then set the status to "Ready to start" and say the next step: create the empty repository, clone it, open a session in that folder and use `start-project`. If it is not ready, list what is missing.

## Thinking moves

Use these when they help, not as a checklist.

- **Problem before solution.** If the owner starts with a feature or a stack, ask which problem it solves first.
- **Look for what exists.** For "What exists already", search for real alternatives and cite them. Building your own is a valid answer; record why the alternatives do not fit.
- **Cut the first version.** Ask what could be removed and still be worth using. Move the rest to "Out of scope".
- **Name the assumptions.** List what must be true for the idea to work, find the riskiest one, and suggest the cheapest way to check it. Unchecked ones go to "Open questions".
- **Argue against it once** before converging: the strongest case for not building it, or for building something else.

## Rules

- Do not write code, scaffold or create repositories here; that is `start-project`.
- Do not decide for the owner. Propose, then record only what the owner confirms.
- Write the note in English. Keep it short.
- Offer to commit the note when the session ends; do not push without asking.
