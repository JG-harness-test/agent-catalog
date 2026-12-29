# Agent catalog

Skills, MCP servers and prompts for agents on kagent. A skill or a prompt is text an agent follows, and an MCP server
gives it tools whose descriptions it follows too, so a bad one can misuse whatever access that agent has. Here each
one has an owner, gets a review, and is used only as it was reviewed.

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

## Propose an MCP server

```
mcp/<name>/about.json   as for a skill, with its address and which tools agents may have
mcp/<name>/tools.json   what those tools say about themselves, recorded from the server
```

```json
{
  "owner": "<GitHub login>",
  "team": "docs",
  "purpose": "One sentence.",
  "teams": ["docs"],
  "url": "http://notes.example:8080/mcp",
  "tools": {"list_notes": "read", "add_note": "write"},
  "trial": "A request that needs only the tools that read."
}
```

Name only the tools agents need: the gateway in front of the server refuses the others. A person has to approve each
call of a tool that writes. The platform connects the server first and records `tools.json`, so talk to it early. For now it
takes only servers of our own, which know the person an agent works for. No keys or tokens belong here.

## Propose a prompt

```
prompts/<agent>/about.json   who answers for it
prompts/<agent>/prompt.md    the whole text, at most 20 kB
```

```json
{
  "owner": "<GitHub login>",
  "team": "docs",
  "purpose": "One sentence.",
  "trial": "A request that shows the agent at work and changes nothing."
}
```

A prompt is for one agent of one team, and the folder has that agent's name. The platform adds how to reach GitHub. In a
team's namespace every agent needs an approved prompt, and gets that text and no other.

To try an idea first, use namespace `kagent`: an agent there may have any prompt, but the platform's
broker gives a new one no access to GitHub or notes.

## What happens to it

1. **Check.** Plain text files only, no hidden files or invisible characters, at most 200 kB, and a complete
   `about.json`. The check also lists scripts, links and hidden comments.
2. **Trial.** The platform runs it once with an agent that may only read, and posts what it did.
3. **Review.** An owner in `.github/CODEOWNERS` reads it and approves. `main` takes nothing else.
4. **Release.** The platform allows exactly the skills, by digest, the MCP servers and tools, and the prompts on `main`,
   for the teams named. The cluster refuses an agent with anything else.

If an MCP server later says something else about an approved tool, no agent gets into it until the new text was reviewed.

A changed skill is a new version, and goes the same way. To withdraw one, remove its folder: no agent can be
given it any more, and the release names the agents that still have it.

The check cannot tell good advice from bad. That is what the review is for.

## Skills from elsewhere

`code-review`, `diagnosing-bugs`, `tdd`, `implement` and `setup-matt-pocock-skills` are Matt Pocock's, from
https://github.com/mattpocock/skills, with a small fix in the last one. Each keeps its MIT license in `files/LICENSE`.
