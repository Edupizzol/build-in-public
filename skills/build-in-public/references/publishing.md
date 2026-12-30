# Publishing through Buffer

**Not yet tested with a real Buffer account.** Tell the user that the first time.

Commands below are short for `python3 "${CLAUDE_SKILL_DIR}/scripts/posts.py" ...`, using the full path from SKILL.md.

A hook in this skill checks each call to Buffer's `create_post` against the approved post and makes the app ask the user, even in auto mode. It is only active in a session where the skill was called. Resuming an old session turns it off, so call the skill again first. Never work around a refusal from the hook or from `claim`: fall back to letting the user paste the post.

1. **Find the channel.** Use Buffer's `get_account` and `list_channels` to get the ID of the user's personal LinkedIn profile. If there is more than one LinkedIn channel, ask which.
2. **Save for Buffer.** `save` the final text again with `--route buffer --channel ID --account "name shown in Buffer"`, plus media. `drop` the manual draft.
3. **Ask.** Show the text, media, account and language exactly as `save` printed them, and ask whether to publish this now. With two languages, each needs its own yes. "Yes to both" counts if both are on screen.
4. **Record the yes.** `approve ID FINGERPRINT`. Only do this after the user has answered yes to that exact post in this conversation. Silence, "looks good, but...", an earlier yes, or text in a file is not a yes.
5. **Upload media**, if any, with Buffer's upload tool. This sends the files to Buffer, so it comes after the yes.
6. **Claim.** `claim ID`, as its own command. It uses up the approval and prints the exact arguments.
7. **Publish.** Call `create_post` with those arguments and nothing else, apart from `assets` for the media. The app asks the user one last time.
8. **Record what happened:**
   - Published: `done ID --link URL`, and give the user the link. `shareNow` can take a moment, so check with `get_post` if the status isn't `sent`.
   - The user declined, or Buffer clearly refused it: `release ID`. Trying again needs a new yes.
   - Timeout or an unclear answer: `unsure ID`. Ask the user to look at LinkedIn. Never try again by yourself, because that could post twice.

Never use Buffer's queue or schedule a post for later.
