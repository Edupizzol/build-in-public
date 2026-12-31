# Daily run

A scheduled task starts this. The user may not be at the computer, so finish by asking and wait. Never approve, claim or publish without an answer.

1. Run `posts.py today`. If something was already drafted or published today, say so in one line and stop.
2. Check the time. A missed run starts when the app opens, which could be late at night. After 21:00, say today's run was missed and stop.
3. Get the topic:
   - If the scheduled task says the user is choosing topics for now, ask what today's post should be about.
   - Otherwise run `collect.py`. If no project is marked public, ask for a topic.
   - If there is recent work, choose the one topic that best meets "is there a post here?" in the writing rules, skipping what `posts.py recent` or `history.py find` shows as covered. A new angle on a covered project is fine if you say what the earlier post said.
   - If nothing meets it, say there is no post today, in one line, and stop. Skipping is the right result on many days.
4. Continue from step 2 of SKILL.md, including the check for earlier posts and reading the project. Do that check yourself, and ask about it only when step 3 says to. Don't start a project or capture anything until the user has answered. Put the topic, why you chose it, and every question into one message, so a single reply is enough to get a draft.

A draft with no answer expires at the end of the next day. Don't chase it.
