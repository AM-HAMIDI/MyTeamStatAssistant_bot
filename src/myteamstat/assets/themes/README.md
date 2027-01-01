# Themes

Each JSON file here is one theme. Choose one in Telegram with **Theme** or `/theme`.

## Make your own

1. Copy a file to a folder named `themes` next to your `.env`, for example `themes/mine.json`.
2. Change it. Anything you leave out comes from `midnight.json`.
3. Press **Theme** in Telegram. No restart is needed.

| Part | Meaning |
|---|---|
| `title` | Name shown in Telegram |
| `colors` | Colors of the images, such as `#1e293b` |
| `buttons` | `icon` of each main button, and a `style`: `primary` (blue), `success` (green) or `danger` (red) |
| `icons` | Symbols at the start of alerts |

Telegram offers only these three button colors. Everything else in the chat follows
the theme of your Telegram app.

See a theme without Telegram: `myteamstat preview pictures` draws every theme into the
folder `pictures`.
