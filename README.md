# build-in-public

A Claude Code skill that turns what you're working on into a LinkedIn post, and publishes it only after you say yes to that exact text.

It reads your project, asks only what the files can't say, takes real screenshots, and writes one post with the caption in Portuguese and then in English.

> **Em português:** uma skill do Claude Code que transforma o que você está construindo em um post para o LinkedIn. Ela lê o projeto, pergunta só o que falta, tira prints reais e escreve um post com a legenda em português e depois em inglês. Nada é publicado sem o seu "sim" para aquele texto exato.

[How it works](#how-it-works) · [Install](#install) · [Use it](#use-it) · [Privacy](#privacy) · [Status](#status) · [Development](#development)

## What a post looks like

You type:

```
/build-in-public I fixed the bug that made my game's enemies walk through walls
```

After a few questions, you get something like this. The project and the facts are invented:

> Os inimigos do meu jogo atravessavam paredes, mas só depois do segundo save. (English below)<br>
> O mapa carregava antes das colisões, e por um instante não havia parede nenhuma. Troquei a ordem das duas linhas e o bug sumiu.
>
> English:
>
> The enemies in my game walked through walls, but only after the second save.<br>
> The map loaded before the collisions, so for a moment there were no walls at all. I swapped two lines and the bug was gone.

The skill matches the tone of your earlier posts, never uses emojis, and tells you when there isn't enough for a post.

## How it works

1. **Topic.** You give one, or it suggests ideas from your public projects.
2. **History.** It compares the topic with your earlier posts, and asks you only if it can't check.
3. **Questions.** It reads the project and asks only what is missing.
4. **Draft.** It writes the post and captures real screenshots or a clip.
5. **Checks.** Scripts look for private names, keys and emojis.
6. **Your review.** You see the exact text and images. Any change makes a new draft and goes back to step 5.
7. **Publishing.** You paste it into LinkedIn, or say yes and it goes through Buffer.

What it always follows:

- **Every fact has a source.** It comes from you or from the project, because the post goes out under your name.
- **A yes covers one exact post.** Changing the text, an image or the account cancels it. Before anything reaches Buffer, a [hook](skills/build-in-public/scripts/gate.py) blocks what you didn't approve and asks you again, even in auto mode.
- **No repeated topics.** It checks what you already posted, including posts made without the skill.
- **No browser automation on LinkedIn.** LinkedIn prohibits it. You paste the post, or it goes through [Buffer](https://buffer.com).

## Install

You need [Claude Code](https://code.claude.com/docs), Git and Python 3.11 or later. There are no Python packages to install.

```bash
git clone https://github.com/Edupizzol/build-in-public.git
```

```bash
cd build-in-public
```

Link the skill into Claude's skills folder. Keep this exact location, because the publishing hook looks for it there:

```bash
mkdir -p ~/.claude/skills && ln -s "$PWD/skills/build-in-public" ~/.claude/skills/build-in-public
```

Then create your project list and edit it. A project that isn't marked public there is treated as private:

```bash
mkdir -p ~/.config/build-in-public && cp -n config/projects.example.toml ~/.config/build-in-public/projects.toml && chmod 600 ~/.config/build-in-public/projects.toml
```

Optional extras:

| For | You need |
|---|---|
| Screenshots of web projects | Chromium or Chrome, and Node 22 or later |
| Clips | The same, plus ffmpeg |
| Finding private text inside images | tesseract |
| Publishing without copy and paste | A Buffer account with LinkedIn, connected to Claude |

If it can't take a screenshot, it asks you for an image.

## Use it

In a new Claude Code session, in any folder:

| Command | What it does |
|---|---|
| `/build-in-public <topic>` | Drafts a post about that |
| `/build-in-public ideas` | Suggests up to three topics from recent work in public projects |
| `/build-in-public import my LinkedIn posts` | Explains how to export your old posts, then imports the file |
| `/build-in-public daily` | Looks for one topic worth posting, or says there is none today |

`daily` is meant for a scheduled task. [Here is how to set it up](docs/daily-task.md).

Both languages in one post is the default. You can choose only Portuguese or only English when it asks.

## Privacy

- **Private by default.** The skill doesn't open or mention a project you marked private, and asks before mentioning one that isn't listed.
- **Checked twice.** Private names are filtered out before drafting, then looked for again in the finished text and images.
- **Your data stays out of this repo.** The project list is in `~/.config/build-in-public/`. Drafts, approvals, imported posts and images are in `~/.local/share/build-in-public/`.
- **Nothing goes to Buffer before your yes,** and this project stores no Buffer token.

The checks only find names they know, and can miss text inside an image. Your final look still matters.

## Status

| Part | State |
|---|---|
| Drafting, screenshots and approval | Working |
| Publishing a post with one image through Buffer | Working, tested with a real post |
| Reading earlier posts from Buffer | Working |
| Clips and several images through Buffer | Not tested with a real account |
| Importing LinkedIn's data export | Built, not tested with a real export |
| Daily task | Instructions ready, not run on a schedule yet |
| Other networks | Only LinkedIn for now. [How to add one](skills/build-in-public/references/adding-a-network.md) |

## Development

| Path | What it holds |
|---|---|
| [`skills/build-in-public/SKILL.md`](skills/build-in-public/SKILL.md) | The steps Claude follows |
| [`skills/build-in-public/references/`](skills/build-in-public/references/) | Writing rules, publishing and other details, read when needed |
| [`skills/build-in-public/scripts/`](skills/build-in-public/scripts/) | Checks, history, capture, approvals and the hook |
| [`tests/`](tests/) | Tests, with invented projects |
| [`docs/`](docs/) | Design and research |

Run the tests:

```bash
python3 -m unittest discover tests
```

If you commit to this repo, turn on the check that keeps your project names out of it:

```bash
git config core.hooksPath .githooks
```

To understand the decisions, read:

- [Design](docs/design.md): approval, privacy and what was rejected
- [What makes a post work, and what looks AI-written](docs/research-posts.md)
- [Ways to publish to LinkedIn, and its rules on automation](docs/research-publishing.md)
- [Writing rules the skill follows](skills/build-in-public/references/writing-rules.md)

## License

[MIT](LICENSE)
