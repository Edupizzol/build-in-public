# Bringing in old posts

The user does the LinkedIn part. Don't open LinkedIn for them, and don't read posts through a browser: LinkedIn prohibits automated reading.

## All of them, from LinkedIn's data export

Tell the user, on a computer (it isn't available on mobile):

1. On LinkedIn, click **Me** > **Settings & Privacy** > **Data Privacy**.
2. Under **How LinkedIn uses your data**, click **Download your data**.
3. Choose the data that includes **Shares**, which is LinkedIn's name for posts. If it isn't offered on its own, choose the larger download.
4. Click **Request archive**. LinkedIn emails a link: within minutes for specific data, within 24 hours for the larger download. The link works for 72 hours.
5. Download it and tell you where the file is. There is no need to unzip it.

Then run:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/history.py" import ~/Downloads/THE_FILE.zip
```

Here `${CLAUDE_SKILL_DIR}` is the folder that holds SKILL.md. The script opens only the Shares file. Don't open the rest of the archive, which holds messages and contacts. If the script can't recognize the columns, show the user the header names it prints.

Importing again later adds the new posts without repeating old ones. Suggest it when the export is older than work they want to post about. Tell them they can delete the archive afterwards, but don't delete it yourself.

Posts without text, such as plain reposts, are left out. Text inside images isn't read.

## One post

Ask the user to paste the text, then save it:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/history.py" add old-post.txt --date 2026-01-31 --link URL
```

Leave out the date or link if they don't know it. If they have only a link, ask what the post covered and save that sentence as the text, with the project's name in it.
