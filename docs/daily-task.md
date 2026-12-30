# Setting up the daily task

In the Claude desktop app, open **Code**, then **Scheduled**, and create a task:

- **Name:** `build-in-public-daily`
- **Only on this computer:** on (under Advanced settings)
- **Folder:** any folder you trust, such as this repo
- **Schedule:** weekdays at 14:30
- **Instructions:**

```
Call the build-in-public skill with the argument "daily" and follow its daily instructions.

Never publish, approve or claim a post without my explicit yes, in this conversation, to that exact post. If I don't answer, do nothing more. If the skill isn't available, say so and stop.
```

Then click **Run now** once. The first run may ask for permission to use the skill's scripts.

It runs only while the app is open and the computer is awake. If no project is marked public, it asks for a topic.
