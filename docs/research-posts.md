# What makes a LinkedIn post work, and what makes it look AI-written

Researched on 30 December 2026. The rules drawn from this are in [writing-rules.md](../skills/build-in-public/references/writing-rules.md).

## How to read the evidence

Most numbers about LinkedIn come from companies that sell scheduling, writing or AI-detection tools. Their samples are large, but they contain only their own customers' posts, and nearly all of the results are correlations. Each finding has a grade:

- **Official**: LinkedIn said it. That shows intent, not how large the effect is.
- **Good**: large sample, each account compared with itself, or peer-reviewed.
- **Fair**: large sample with a weaker comparison.
- **Weak**: opinion, a second-hand figure, or no method given.

## Findings that matter most

### LinkedIn limits generic AI-looking posts (Official)

In May 2026 LinkedIn said that content which seems AI-generated and has no clear perspective is less likely to spread beyond the author's own network. It claims 94% accuracy at spotting generic content in early tests, a figure nobody outside has checked ([LinkedIn](https://news.linkedin.com/2026/keeping-conversations-real-on-linkedin)).

AI help is allowed. The help page asks for the member's own voice and experience, and recommends telling readers when AI did much of the work and that isn't obvious ([LinkedIn Help](https://www.linkedin.com/help/linkedin/answer/a1481496)). Members can also flag a post as AI slop. In October LinkedIn's editor in chief said polished posts run through a chatbot tend to do badly, and that views of content classed as slop had fallen 40% ([CNN](https://www.cnn.com/2026/10/18/tech/linkedin-fighting-ai-posts)).

For this project, the raw material matters more than the wording. A generic post with the AI vocabulary removed is still generic.

### Engagement bait is also reduced (Official)

LinkedIn names "comment to agree" prompts, recycled posts, and videos that don't match their text ([LinkedIn, March 2026](https://news.linkedin.com/2026/ImprovingTheFeed)).

Metricool, on 673,658 posts, found that posts with a direct question got 77% more comments and those with a comment call to action got 80% more ([Metricool](https://metricool.com/pt/tendencias-do-linkedin/)). *Fair.* The two fit together if the question is one the author wants answered.

### Time spent reading counts (Official, but old)

LinkedIn's engineers described using dwell time, meaning how long people stay on a post, in feed ranking in [May 2020](https://www.linkedin.com/blog/engineering/feed/understanding-feed-dwell-time). The feed has since been rebuilt around language models, so its current weight is unknown.

## Writing the post

| Topic | What the data says | Grade |
|---|---|---|
| First line | In posts over 600 characters, a first line under 40 characters went with 8–10% more impressions ([FeedHive](https://www.feedhive.com/blog/linkedin-post-character-limit), 12,000 posts, compared within each account) | Good, small effect |
| "See more" cut | LinkedIn publishes no number. Guides say about 140 characters on mobile and 210 on desktop. FeedHive says the cut is by lines, so a blank line uses up preview space | Weak on the number |
| Length | 1,500–3,000 characters went with 17–25% more impressions (FeedHive). Another study, scoring writers against their own median, found almost no difference (Depost, [reported by Boykli](https://www.boykli.com/blog/linkedin-post-length-data)) | Mixed |
| Maximum | 3,000 characters ([LinkedIn Help](https://www.linkedin.com/help/linkedin/answer/a528176)) | Official |
| Hashtags | Posts with none got 5–6% more impressions than the account's norm. Posts with any were 2–10% below it (FeedHive) | Good, small effect |

Long posts may do better because they are the ones with a real story. Padding a thin one shouldn't be expected to help.

## Format

| Source | Finding | Grade |
|---|---|---|
| [Socialinsider](https://www.socialinsider.io/blog/linkedin-content-study/), Q3 2026, company pages | Engagement rate: documents and multi-image 6.40%, video 5.25%, single image 4.70%, text 3.50%, links 2.50% | Fair; company pages, not people |
| [Buffer](https://buffer.com/resources/how-often-to-post-on-linkedin/) | Carousels had the highest median engagement, text the lowest | Fair |
| FeedHive | Text-only posts got 29–31% *more* impressions, but about 5% fewer reactions, comments and reposts | Good, one tool's users |

These disagree partly because they measure different things: how many people saw a post, and how many of those reacted. No format wins on both. A real screenshot or clip is still a good default here because it proves the work exists, which is a judgement and not a measured result.

## Links

MagicPost compared 865,980 posts with the same author's other posts, matching for how promotional they were ([study](https://magicpost.in/blog/linkedin-external-links-reach)). *Good.*

- A plain URL in the text cost about 3% of impressions.
- A link preview card as the only visual cost about 35%.
- Putting the link in the first comment instead made no measurable difference.

Simpler comparisons show bigger losses, such as 27% fewer impressions on personal profiles (Metricool) and 36% (LinkPost). They don't separate the link from the sales pitch around it. Buffer still advises putting links in comments.

## Timing and frequency

**Frequency.** Buffer compared the same accounts across busier and quieter weeks: 2 million posts, 94,000 accounts. Posting 2–5 times a week went with about 1,182 more impressions per post than posting once, and higher frequencies did better still. Buffer calls 2–5 the sustainable range and warns that frequent low-quality posts don't pay off. *Good, though people may post more in weeks when they have more to say.*

**Time.** Sources disagree. Buffer's 4.8 million posts favour weekdays from 15:00 to 20:00 local time, with Wednesday to Friday strongest ([Buffer](https://buffer.com/resources/best-time-to-post-on-linkedin/)). The Brazilian tool mLabs, citing Sprout Social, gives 12:00 and 17:00 on Tuesdays and Thursdays ([mLabs](https://www.mlabs.com.br/blog/melhor-horario-para-postar-no-linkedin)). *Fair.* I found no solid study limited to Brazil. Late afternoon fits both and is a starting point to test.

## What makes text look AI-written

### Can readers tell?

Studies conflict:

- People who use language models a lot for writing were very good at it. A majority vote of five got 1 of 300 articles wrong ([Russell et al., ACL 2025](https://arxiv.org/abs/2501.15654)).
- In a LinkedIn-style experiment with 214 people, readers judged AI-edited posts at 49% accuracy, close to chance. AI editing had no detectable effect on trust ([Joos et al., 2026 preprint](https://arxiv.org/abs/2611.06660)). Those were human drafts edited by AI, not posts written from nothing.

A tech audience probably looks more like the first group. That is a guess.

Detectors aren't a good target either. They wrongly flagged non-native English writers ([Liang et al., 2023](https://arxiv.org/abs/2304.02819)), which matters to a Brazilian writing in English. The goal is a post that is specific and true, not a detector score.

### Signs in English

[Pangram](https://www.pangram.com/signs-of-ai-writing) compared AI and human text. It sells a detector, so *Fair*:

| Sign | How much more common in AI text |
|---|---|
| Markdown in plain text | 12× |
| Stock AI phrases | 12× |
| Em dashes | 10× |
| Bullet lists | 9× |
| Groups of three | 4× |
| "Not just X but Y" | 3× |
| Emoji overall | 2×, with check marks and warning signs far higher |

The Economist's 2026 comparison, [as reported by Fast Company Brasil](https://fastcompanybrasil.com/ia/esqueca-o-travessao-esses-sinais-entregam-se-um-texto-foi-feito-por-ia/), disagrees about dashes: only Claude used more than human writers did. This skill runs on Claude, so the dash rule stays. It also found long sentences of similar length, less punctuation, and "it's not X, it's Y". I haven't read the original.

Vocabulary shifts are well documented in academic English. At least 13.5% of 2024 biomedical abstracts showed signs of language-model use, based on words that suddenly became common ([Kobak et al.](https://arxiv.org/abs/2406.07016)).

### Signs in Portuguese

**This is the weakest part of the research.** I found no study measuring AI vocabulary in Brazilian Portuguese. The structural signs above probably carry over. The Portuguese word list in the writing rules is editorial judgement, so real edits to drafts should correct it over time.

## Claims not used

- **"AI posts get 45% less engagement."** From Originality.ai, which sells detection. Its later study was mixed by topic: AI-labelled posts did 75% better in leadership and inspiration, and human posts did better in marketing and strategy ([PPC Land](https://ppc.land/over-half-of-linkedin-posts-are-now-likely-ai-but-authenticity-still-wins/)).
- **"Over 80% of LinkedIn posts are AI."** That comes from 5,000 posts of at least 100 words found through chosen searches, not the whole site ([Originality.ai](https://originality.ai/blog/ai-content-published-linkedin)).
- **Any exact "see more" character count, "golden hour" rule or ideal hashtag number.** I found no reliable source for these.

## What would settle it

The account's own results. After about 20 posts, compare impressions and comments by format, length and language. Even then, small differences will mostly be noise.
