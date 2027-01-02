# Решалка спора — Android 35 emulator

**16/16 passed**

| # | Check | Result | Note |
|---|---|---|---|
| 1 | Launch | ✅ | Settle It / 🔊 / 📤 Share / Tap the coin or shake the phone / 🪙 Coin / 🎲 Dice / 🎡 Wheel / 🔮 Yes/No |
| 2 | Coin flip (7 flips) | ✅ | outcomes seen: ['Heads'] |
| 3 | Dice 1/2/3 with correct sum | ✅ | 🎲 4 / 🎲 5 + 2 = 7 / 🎲 3 + 3 + 6 = 12 |
| 4 | Wheel spin (default options) | ✅ | 🎡 Sushi |
| 5 | Wheel custom options (Alice/Bob/Carol) | ✅ | seen: ['🎡 Alice', '🎡 Bob', '🎡 Carol'] |
| 6 | Wheel rejects a single option | ✅ | kept previous options after 1-option save: 🎡 Alice |
| 7 | Yes/No ball | ✅ | seen: ['🔮 Better not', '🔮 No way', '🔮 Very doubtful'] |
| 8 | Sounds play and the 🔊/🔇 button mutes them | ✅ | sound on: [01-02 20:43:07:467 pla] -> [01-02 20:43:29:098 pla]; muted (🔇=True): [01-02 20:43:29:098 pla] -> [01-02 20:43:29:098 pla]; unmute=True |
| 9 | Sounds also play when the phone is on vibrate | ✅ | set-ringer-mode: ok; sound on vibrate: [01-02 20:43:29:098 pla] -> [01-02 20:43:55:932 pla] |
| 10 | Shake triggers the current page | ✅ | result after shake: Heads |
| 11 | Share opens the system share sheet | ✅ | mCurrentFocus=Window{fed50fb u0 com.android.intentresolver/com.android.intentresolver.ChooserActivityLauncher} |
| 12 | Options, dice count and tab survive restart | ✅ | wheel: 🎡 Bob; dice: 🎲 1 + 2 + 3 = 6 |
| 13 | Russian UI | ✅ | title ok=True; coin=Решка; Решалка спора / 🔊 / 📤 Поделиться / Нажми на монетку или встряхни телефон / Решка / 🪙 Монетка / 🎲 Кубики / 🎡 Колесо / 🔮 Да/Нет |
| 14 | Hebrew UI (RTL) | ✅ | title ok=True; coin=עץ; מכריע ויכוחים / 🔊 / 📤 שיתוף / לחצו על המטבע או נערו את הטלפון / עץ / 🪙 מטבע / 🎲 קוביות / 🎡 גלגל / 🔮 כן/לא |
| 15 | Rapid taps and tab switching | ✅ | rapid taps on every page |
| 16 | No crashes in logcat | ✅ |  |
