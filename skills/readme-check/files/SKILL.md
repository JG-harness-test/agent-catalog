---
name: readme-check
description: Check a README against the repository it describes, and correct what is no longer true. Use when asked to check, verify or update a README.
---

# README check

A README is wrong when a reader who follows it gets stuck or believes something false. Look for that, not for style.

## Steps

1. **List the claims.** Read the README and write down each thing it states that the repository can confirm or deny:
   commands, paths, file names, versions, ports, environment variables, defaults, features, links to files.
2. **Check each claim** against the files, not against another document. Run a command when it is safe and the tools
   are there: tests, `--help`, a build. Do not run anything that deploys, publishes, deletes or needs a credential.
3. **Sort them** into *true*, *false* and *not checked*. A claim is false only when you can name the file and line that
   says otherwise. If you could not run a command, it is not checked.
4. **Look for the gap.** Name anything a new reader needs and the README leaves out: a step, a required version, a
   variable without a default. At most three.

## Fixing

Skip this section when the request only asks for a check or a report.

Fix only what is false, and add only what step 4 found. Change the README, never the code. If the README is right and
the code looks wrong, report it and leave both alone. Keep the README's tone, order and formatting.

## Report

A table with one row per claim that is false or not checked: the claim, what is true, and the file and line that show
it. Then one line with the number of claims that are true. If everything is true, say so and change nothing.
