# Agent catalog

Skills that teams share with coding agents on kagent. A skill is text an agent follows, so a bad one can
misuse whatever access that agent has. Here each one has an owner, gets a review, and is used only in the
exact version that was reviewed.

This belongs to a proof of concept in a throwaway organization.

## Propose a skill

Add a folder and open a pull request:

```
skills/<name>/about.json      who answers for it, and which teams may use it
skills/<name>/files/SKILL.md  the skill, with any other text files it needs
```

```json
{
  "owner": "<GitHub login>",
  "team": "docs",
  "purpose": "One sentence.",
  "teams": ["docs"],
  "trial": "A request that shows the skill at work, for the trial run."
}
```

`teams` lists who may use it: `core`, `docs`, or `all`. `trial` is optional, and so is `source` for a skill copied
from elsewhere. `python3 tools/catalog.py check` says what is wrong, and what a reviewer should look at.

## What happens to it

1. **Check.** Plain text files only, no hidden files or invisible characters, at most 200 kB, and a complete
   `about.json`. The check also lists scripts, links and hidden comments.
2. **Trial.** The platform runs the skill once with an agent that may only read, and posts what it did.
3. **Review.** An owner in `.github/CODEOWNERS` reads the skill and approves. `main` takes nothing else.
4. **Release.** The platform computes the digest of each skill on `main` and allows exactly those, for the teams
   named. The cluster refuses an agent with any other skill.

A changed skill is a new version, and goes the same way. To withdraw one, remove its folder: no agent can be
given it any more, and the release names the agents that still have it.

The check cannot tell good advice from bad. That is what the review is for.

## Skills from elsewhere

`code-review`, `diagnosing-bugs`, `tdd`, `implement` and `setup-matt-pocock-skills` are Matt Pocock's, from
https://github.com/mattpocock/skills, with a small fix in the last one. Each keeps its MIT license in `files/LICENSE`.
