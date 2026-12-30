# Adding a network

Do this only when the user has named the network.

1. Research what works there, and write its rules in `references/`. Don't reuse LinkedIn's rules: length, tone, links and tags differ. The "avoid" lists in `writing-rules.md` and the check for private names still apply.
2. Add it to `NETWORKS` in `scripts/platforms.py`, with its character limit and rules file. Check how the network counts characters.
3. Add it to the routes that support it in `ROUTES`. Buffer supports several, but some need extra settings that the gate doesn't allow yet, so extend `handoff` and its tests.
4. Write a new version for that network from the facts. It is a separate post with its own approval.
