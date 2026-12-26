# Telegram Bot API helper

## Setup
1. Open `@BotFather`, run `/newbot`, choose a name and username ending in `bot`.
2. Copy the token into a local `.env` file based on `.env.example`. Never paste it into chat, screenshots, issues, or commits.
3. Start a private chat with the bot and send `/start`.
4. To read group messages, add the bot to the group. In BotFather: `/mybots` → bot → Bot Settings → Group Privacy → Turn off. Then remove and re-add the bot if Telegram requires it.
5. Bots only receive updates after they join; they cannot read old group history.

## Usage
```bash
export TELEGRAM_BOT_TOKEN='...'
python3 telegram_bot.py get-me
python3 telegram_bot.py updates --limit 20
python3 telegram_bot.py send CHAT_ID "Halo dari Star"
```

`chat_id` appears in `getUpdates` after the user/group sends a message.
