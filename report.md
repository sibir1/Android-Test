# Решалка спора — Android 34 emulator

**16/16 passed**

| # | Check | Result | Note |
|---|---|---|---|
| 1 | Launch | ✅ | Settle It / 🔊 / 📤 Share / Tap the coin or shake the phone / 🪙 Coin / 🎲 Dice / 🎡 Wheel / 🔮 Yes/No |
| 2 | Coin flip (7 flips) | ✅ | outcomes seen: ['Heads', 'Tails'] |
| 3 | Dice 1/2/3 with correct sum | ✅ | 🎲 6 / 🎲 6 + 5 = 11 / 🎲 3 + 3 + 1 = 7 |
| 4 | Wheel spin (default options) | ✅ | 🎡 Sushi |
| 5 | Wheel custom options (Alice/Bob/Carol) | ✅ | seen: ['🎡 Alice', '🎡 Bob', '🎡 Carol'] |
| 6 | Wheel rejects a single option | ✅ | kept previous options after 1-option save: 🎡 Carol |
| 7 | Yes/No ball | ✅ | seen: ['🔮 No', '🔮 Very doubtful', '🔮 Yes!'] |
| 8 | Sounds play and the 🔊/🔇 button mutes them | ✅ | sound on: [01-02 20:43:13:054 pla] -> [01-02 20:43:35:375 pla]; muted (🔇=True): [01-02 20:43:35:375 pla] -> [01-02 20:43:35:375 pla]; unmute=True |
| 9 | Sounds also play when the phone is on vibrate | ✅ | set-ringer-mode: ok; sound on vibrate: [01-02 20:43:35:375 pla] -> [01-02 20:44:02:875 pla] |
| 10 | Shake triggers the current page | ✅ | result after shake: Tails |
| 11 | Share opens the system share sheet | ✅ | mCurrentFocus=Window{fbff082 u0 com.android.intentresolver/com.android.intentresolver.ChooserActivity} |
| 12 | Options, dice count and tab survive restart | ✅ | wheel: 🎡 Carol; dice: 🎲 3 + 5 + 3 = 11 |
| 13 | Russian UI | ✅ | title ok=True; coin=Решка; Решалка спора / 🔊 / 📤 Поделиться / Нажми на монетку или встряхни телефон / Решка / 🪙 Монетка / 🎲 Кубики / 🎡 Колесо / 🔮 Да/Нет |
| 14 | Hebrew UI (RTL) | ✅ | title ok=True; coin=עץ; מכריע ויכוחים / 🔊 / 📤 שיתוף / לחצו על המטבע או נערו את הטלפון / עץ / 🪙 מטבע / 🎲 קוביות / 🎡 גלגל / 🔮 כן/לא |
| 15 | Rapid taps and tab switching | ✅ | rapid taps on every page |
| 16 | No crashes in logcat | ✅ |  |
