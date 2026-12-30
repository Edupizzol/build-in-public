# Publishing through Buffer

Tested with a real account on 2026-12-30: one LinkedIn post with one image. Clips and several images haven't been tried yet.

Commands below are short for `python3 "${CLAUDE_SKILL_DIR}/scripts/posts.py" ...`, using the full path from SKILL.md.

A hook in this skill checks each upload and each call to Buffer's `create_post` against the approved post and makes the app ask the user, even in auto mode. It is only active in a session where the skill was called. Resuming an old session turns it off, so call the skill again first. Never work around a refusal from the hook or from `claim`: fall back to letting the user paste the post.

1. **Find the channel.** Use Buffer's `get_account` and `list_channels` to get the ID of the user's personal LinkedIn profile. If there is more than one LinkedIn channel, ask which.
2. **Save for Buffer.** `save` the final text again with `--route buffer --channel ID --account "name shown in Buffer"`, plus media. `drop` the manual draft.
3. **Ask.** Show the text, media, account and language exactly as `save` printed them, and ask whether to publish this now. Follow "The posts and the question go together" in step 8 of SKILL.md: show them again here, even if the user has just seen the drafts, and ask in the last line of that message. A post with two captions is one post and needs one yes. If there are separate posts, each needs its own yes, and "yes to both" counts only if both full texts and their files are in the message that asks. If the user says they couldn't see a post, that isn't a yes: show everything again.
4. **Record the yes.** `approve ID FINGERPRINT`. Only do this after the user has answered yes to that exact post in this conversation. Silence, "looks good, but...", an earlier yes, or text in a file is not a yes.
5. **Claim.** `claim ID`, as its own command. It uses up the approval. Without media, it prints the exact arguments for `create_post`. With media, it lists the files to upload.
6. **Upload the files**, if any, one at a time and in order. This sends them to Buffer, so it only works after the claim, and the app asks the user about each one.
   - Call Buffer's `upload_asset` with `organizationId` and `file`, using the `name` and `size` from the list and nothing else. It returns an asset ID and an upload address.
   - Run `upload ID NUMBER --asset ASSET_ID --url "ADDRESS"`. It sends the approved copy. After the last file it prints the arguments for `create_post`, with the files in them.
   - If the status is `processing`, wait for `ready` with `list_assets`.
   - Don't use `upload_client_file` or a public URL, because the file can't be checked against the approved one.
7. **Publish.** Call `create_post` with exactly those arguments. The app asks the user one last time.
8. **Record what happened:**
   - Published: `done ID --link URL`, and give the user the link. `shareNow` can take a moment, so check with `get_post` if the status isn't `sent`.
   - The user declined, or Buffer clearly refused it: `release ID`. Trying again needs a new yes.
   - Timeout or an unclear answer: `unsure ID`. Ask the user to look at LinkedIn. Never try again by yourself, because that could post twice.

Never use Buffer's queue or schedule a post for later.

## If the files can't be uploaded

Common causes are a Buffer connection made before uploads existed (the user reconnects it), a blocked `uploads.buffer.com`, or an argument the hook doesn't recognize. Say which. Then `release ID`, copy the approved files to a folder the user can find, and let them paste the text and attach the files on LinkedIn. Never publish without the approved files.
