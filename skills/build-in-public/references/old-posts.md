# Bringing in old posts

Don't open LinkedIn for them, and don't read posts through a browser: LinkedIn prohibits automated reading.

## From Buffer

Buffer also lists posts the user made directly on LinkedIn. Use only `get_account`, `list_channels` and `list_posts` here. Never create, edit or delete anything.

1. Get the organization with `get_account` and the user's personal LinkedIn channel with `list_channels`.
2. Call `list_posts` with that channel in `channelIds`, `status: ["sent"]` and `first: 100`. If there is another page, call it again with `after`, until there are none.
3. Save each result, unchanged, to its own temporary file outside any repo. If the app already saved a long result to a file, use that file. If you have to write it yourself, keep each post's `status`, `via`, `text`, `sentAt`, `dueAt`, `channelService` and `externalLink` exactly as they came, as a JSON list.
4. Import the files, then delete the ones you wrote:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/history.py" import-buffer page1.json page2.json
```

Posts already known from the LinkedIn export aren't repeated. Buffer may not have every post, and new ones can take a day to appear, so only the export makes the check complete. Still, once Buffer was read today, finding nothing is enough to go on without asking, as step 3 of SKILL.md says.

## All of them, from LinkedIn's data export

The user does this part. Tell the user, on a computer (it isn't available on mobile):

1. On LinkedIn, click **Me** > **Settings & Privacy** > **Data Privacy**.
2. Under **How LinkedIn uses your data**, click **Download your data**.
3. Choose the data that includes **Shares**, which is LinkedIn's name for posts. If it isn't offered on its own, choose the larger download.
4. Click **Request archive**. LinkedIn emails a link: within minutes for specific data, within 24 hours for the larger download. The link works for 72 hours.
5. Download it and tell you where the file is. There is no need to unzip it.

Then run:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/history.py" import ~/Downloads/THE_FILE.zip
```

In this file, `${CLAUDE_SKILL_DIR}` is the folder that holds SKILL.md. The script opens only the Shares file. Don't open the rest of the archive, which holds messages and contacts. If the script can't recognize the columns, show the user the header names it prints.

Importing again later adds the new posts without repeating old ones. Suggest it only when step 3 of SKILL.md says to mention the export. Tell them they can delete the archive afterwards, but don't delete it yourself.

Posts without text, such as plain reposts, are left out. Text inside images isn't read.

## One post

Ask the user to paste the text, then save it:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/history.py" add old-post.txt --date 2026-01-31 --link URL
```

Leave out the date or link if they don't know it. If they have only a link, ask what the post covered and save that sentence as the text, with the project's name in it.
