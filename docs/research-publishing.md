# How posting to LinkedIn can work

Researched on 30 December 2026. This is a reading of public documents, not legal advice.

## Recommendation

1. **Start by pasting by hand** for the first week or two. The skill drafts, the user approves and pastes. This tests the writing without connecting anything.
2. **Then connect Buffer**, and publish through its Claude connector after each approval.
3. **Keep a self-made LinkedIn app as the fallback.** It gives more control, but costs more setup and puts one unclear LinkedIn rule on the user.

## Options compared

| | Paste by hand | Buffer | Own LinkedIn app | Browser bot or session cookie |
|---|---|---|---|---|
| Setup | None | Buffer account, connect LinkedIn | App, LinkedIn Page, privacy policy, login code | Varies |
| Publishes after a yes | No, user pastes | Yes | Yes | Yes |
| Who sees the post first | Nobody | Buffer | Nobody | Varies |
| Keeping access alive | Nothing | Reconnect when Buffer asks | New login at least every 60 days | Breaks often |
| Other networks later | By hand | Yes | One integration each | No |
| Cost | Free | Free plan: 3 channels, 10 scheduled posts per channel | Free | Varies |
| Main risk | Effort | Another company holds access | The clause below | **Prohibited**, account may be restricted |

Buffer's figures come from its [pricing page](https://buffer.com/pricing). Its API can create drafts and [publish straight away](https://developers.buffer.com/examples/create-text-post.html). Typefully, Metricool and others have similar connectors. Buffer is suggested for its free plan and public API, not because the others were tested and lost.

LinkedIn's only connector in Claude's directory posts job ads, not personal posts.

## The official API

**Permission.** `w_member_social` allows creating posts, comments and likes for the member who logs in. It comes with the "Share on LinkedIn" product, which any developer can add without review ([access list](https://learn.microsoft.com/en-us/linkedin/shared/authentication/getting-access)). It can't read posts back. That needs `r_member_social`, which is limited to approved users ([Posts API](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api)), so results would have to be entered by hand.

**Login.** Standard OAuth. Access tokens last 60 days ([docs](https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow)). Automatic refresh is only for approved marketing partners ([docs](https://learn.microsoft.com/en-us/linkedin/shared/authentication/programmatic-refresh-tokens)). If the current token hasn't expired and the user is signed in to LinkedIn, logging in again skips the consent screen.

**Limits.** 150 requests per member per day ([docs](https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/share-on-linkedin)), far more than needed.

**Two endpoints.** The Share guide still documents `/v2/ugcPosts`. The Posts API docs say `/rest/posts` replaces it. The newer one needs a monthly version header, each version is supported for at least a year, and special characters in the text must be escaped. It doesn't build link previews from a URL, so a plain link should stay a plain link. That needs a test.

### The clause that matters

Section 3.1 of the [API Terms](https://www.linkedin.com/legal/l/api-terms-of-use) forbids using the APIs "to automate posting on the LinkedIn Services". LinkedIn also offers this API for posting from apps, so the line is probably human control. That is an interpretation. LinkedIn doesn't define the term there.

A daily job that posts alone would clearly be on the wrong side. A tool where a person reads and approves each post is much easier to defend, but not guaranteed. With an own app, the user is the developer who accepts these terms. With Buffer, Buffer is.

The same terms require an app to have its own user agreement and privacy policy.

### What is prohibited

LinkedIn's [User Agreement](https://www.linkedin.com/legal/user-agreement) and [help page](https://www.linkedin.com/help/linkedin/answer/a1341387) rule out bots, browser extensions and AI agents that automate activity on the website, along with tools that ask for a LinkedIn password or session token. This project won't use them, including through Claude's own browser tools.

## What the user has to do

**For Buffer**

1. Create a Buffer account and read its terms.
2. Connect the personal LinkedIn profile on Buffer's site.
3. Add the Buffer connector in Claude and sign in.
4. Set its publishing tools to always ask for permission. In auto mode this setting may not be applied, so the skill has its own gate too (see [design.md](design.md)).

**For an own app, if chosen later**

1. Have a LinkedIn Page to act as the app's publisher. The [app form](https://www.linkedin.com/help/linkedin/answer/a1667239) asks for one, and it can't be changed later.
2. Publish a short privacy policy and user agreement at a public address.
3. Create the app in the [developer portal](https://www.linkedin.com/developers/apps) and accept the terms.
4. Add "Share on LinkedIn" and "Sign In with LinkedIn using OpenID Connect". The second provides the member ID that posts need.
5. Add the redirect address the login helper will use.
6. Store the client secret locally. Never paste it in a chat or commit it.
7. Log in again before each 60-day expiry.

## Sending images and clips through Buffer

From [Buffer's tool reference](https://developers.buffer.com/guides/integrations/mcp.md#asset-tools), checked on 2026-12-30. Not tried with a real account.

- `upload_asset` takes a file's name and size and returns an ID and an upload address. The computer then sends the file there with one `PUT`, within 30 minutes and up to 100 MB. The post refers to the ID.
- LinkedIn posts take up to 20 images of 10 MB, or one video from 3 seconds to 30 minutes, or one GIF ([Buffer's LinkedIn limits](https://support.buffer.com/articles/using-linkedin-with-buffer-K7tRkGD3mH)). MP4 files between 75 KB and 200 MB play automatically.
- Buffer connections made before 9 December 2026 must be reconnected before they can upload.
- Without Buffer, the user attaches the approved files by hand.

## Reading old posts

Needed so the skill doesn't repeat a topic. Checked on 2026-12-30.

| Option | Verdict |
|---|---|
| [LinkedIn's data export](https://www.linkedin.com/help/linkedin/answer/a1339364) | **Best.** Official, free and complete. Its "Shares" category has the date, link, text and visibility of each post. The user requests it by hand |
| Pasting a post | Works for a few |
| Buffer | **Good addition.** Its connector returned posts made directly on LinkedIn from a personal profile, some over three months old, with text and dates. The [help page](https://support.buffer.com/articles/understanding-sent-post-metrics-within-buffers-publish-dashboard-kppgBDLK6y) mentions this only for LinkedIn Pages, says 50 posts are read when a channel is connected, and gives 30 days of history on the free plan. So the list may be incomplete |
| [Member Data Portability API](https://learn.microsoft.com/en-us/linkedin/dma/member-data-portability/member-data-portability-member/) | Only for members in the European Economic Area and Switzerland |
| LinkedIn's posts API | Reading needs a permission that LinkedIn restricts |
| Reading the site with a script or browser | Prohibited |

## Not verified

- The exact column names in LinkedIn's export. LinkedIn describes the contents, not the format.
- Whether the Buffer connector works inside a scheduled Claude task. Buffer documents [uploading files from the computer](https://developers.buffer.com/guides/integrations/claude.html) through Claude Code, but this wasn't tried.
- Whether the developer portal accepts a local redirect address for this kind of app. LinkedIn's local-app login is something its staff must enable.
- Whether posting through a tool affects reach. No reliable data found.
