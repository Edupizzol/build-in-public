# Writing rules

Evidence for these is in the repo at `docs/research-posts.md`. Rules marked *(judgement)* have no direct data behind them. If the user's own edits contradict a rule, follow the user.

## Before writing: is there a post here?

LinkedIn limits posts that read as generic, so most of the quality is decided before the first sentence. A draft needs at least two of these, taken from the user or from the project itself:

- something specific that happened
- a real number, error message or before/after
- a decision and the option that was rejected
- something that failed or surprised the user
- an opinion the user holds

If there are fewer, ask one or two short questions, such as "What took longest?" or "What would you do differently?". Reuse the user's wording from the answers. If there is still nothing, say there is no post today. Skipping is better than filler.

Never invent an event, number, feeling, quote or lesson. Commits show what changed, not how the user felt or why. Ask about those.

## Shape

- One post, one idea.
- Put the most concrete thing first: the result, the bug or the decision. Under about 40 characters is a good target for the first line, but clear beats short.
- The first two lines must make sense alone, because the rest sits behind "see more". Don't put a blank line between them.
- Length follows the material. A full story often lands between 900 and 1,800 characters, and a single observation can be two sentences. Never pad. The limit is 3,000.
- Plain text only. LinkedIn doesn't render Markdown.
- Stop when the story is over. No summary or moral at the end.
- End with a question only if the user wants the answers. Never "comment YES", "agree?" or "follow for more".
- No hashtags by default. At most one or two if the user wants them, such as an event's official tag.
- A link may go in the text. Avoid a link preview card as the only visual.
- Use a real image or clip when there is one: a screenshot, a recording or a photo. No generated illustrations. *(judgement)*
- No emojis, anywhere, in any language. This is the user's rule, and `posts.py` refuses a post that has one.
- Explain any term that someone outside the field wouldn't know, or drop it. *(judgement)*

## Avoid in any language

- "It's not X, it's Y" and its variants
- groups of three where the third item adds nothing
- em dashes; use a comma, a period or parentheses
- bullet lists for something that is really a story
- several sentences in a row of similar length and shape
- one-sentence paragraphs all the way down
- bold imitated with Unicode letters
- openers that announce instead of telling: "I'm thrilled to share", "Here's what I learned"
- inflated importance: a weekend project is a weekend project
- praise for tools, sponsors or teammates that the user didn't express

Don't plant mistakes or slang to look human. That is fake too.

## English

Avoid: delve, leverage, harness, landscape, journey, game-changer, seamless, robust, unlock, elevate, crucial, testament, "in today's fast-paced world", "the best part?", "let that sink in".

Use contractions and ordinary words. The user is Brazilian: keep their phrasing when it is clear, and fix only what is wrong or confusing.

## Português (Brasil)

Lista feita por julgamento, sem estudo que a comprove. Ajuste com as edições do usuário.

Evite: "mergulhar em", "no cenário atual", "em um mundo cada vez mais", "jornada", "desbloquear", "alavancar", "potencializar", "divisor de águas", "crucial", "robusto", "vale ressaltar", "é importante destacar", "não é sobre X, é sobre Y", "mais do que X, é Y", "e o melhor?", "spoiler:", "Tenho o prazer de anunciar", "muito feliz em compartilhar", "gratidão".

- Escreva como a pessoa falaria com um colega: "a gente", "pra" e "deu certo" cabem se ela escreve assim.
- Evite gerúndio pendurado no fim da frase ("garantindo mais eficiência", "permitindo que...").
- Evite tradução literal do inglês ("no final do dia", "fazer sentido de").
- Mantenha em inglês os termos que o time usa em inglês: deploy, bug, commit.

## Two languages in one post

- Portuguese caption first, then the same caption in English. Same facts, same order, same opening.
- Keep it simple, with ordinary words in both. Each caption must sound natural by itself, so adapt expressions instead of translating word by word.
- End the first line with "(English below)", so readers abroad know to open the post. Separate the captions with a line that says only "English:".
- Put links and hashtags once, after the English caption, with labels both readers understand, such as "Código / Code:".
- The 3,000-character limit covers the whole post. Aim for up to about 1,300 characters per caption. If it doesn't fit, cut the same detail from both.

## Example

The facts here are invented to show the contrast. Don't reuse them.

Generic:

> Thrilled to share that I took part in an amazing hackathon! 🚀 It wasn't just about code, it was about teamwork, innovation and growth.

Specific:

> Our demo broke 20 minutes before judging.
> The API key had hit its free limit, because our tests had been calling the real service all night. We recorded the answers from an earlier run and played those back, and told the judges so.
> Next time the tests get a fake service on day one.

## Check before showing the draft

1. Could someone else post this by changing the project name? If so, it needs more detail.
2. Can every fact be traced to the user or the project?
3. Is anything private, or recognisable even without its name?
4. Do the first two lines work alone?
5. Read it aloud. Would the user say this to a colleague?
