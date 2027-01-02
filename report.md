# Решалка спора — Android 36 emulator

**16/16 passed**

| # | Check | Result | Note |
|---|---|---|---|
| 1 | Launch | ✅ | Settle It / 🔊 / 📤 Share / Tap the coin or shake the phone / 🪙 Coin / 🎲 Dice / 🎡 Wheel / 🔮 Yes/No |
| 2 | Coin flip (7 flips) | ✅ | outcomes seen: ['Heads', 'Tails'] |
| 3 | Dice 1/2/3 with correct sum | ✅ | 🎲 1 / 🎲 5 + 2 = 7 / 🎲 5 + 1 + 2 = 8 |
| 4 | Wheel spin (default options) | ✅ | 🎡 Shawarma |
| 5 | Wheel custom options (Alice/Bob/Carol) | ✅ | seen: ['🎡 Alice', '🎡 Bob', '🎡 Carol'] |
| 6 | Wheel rejects a single option | ✅ | kept previous options after 1-option save: 🎡 Carol |
| 7 | Yes/No ball | ✅ | seen: ['🔮 Definitely yes', '🔮 Maybe'] |
| 8 | Sounds play and the 🔊/🔇 button mutes them | ✅ | sound on: [01-02 20:44:06:736 pla] -> [01-02 20:44:30:125 pla]; muted (🔇=True): [01-02 20:44:30:125 pla] -> [01-02 20:44:30:125 pla]; unmute=True |
| 9 | Sounds also play when the phone is on vibrate | ✅ | set-ringer-mode: ok; sound on vibrate: [01-02 20:44:30:125 pla] -> [01-02 20:44:58:108 pla] |
| 10 | Shake triggers the current page | ✅ | result after shake: Tails |
| 11 | Share opens the system share sheet | ✅ | mCurrentFocus=Window{a4559d5 u0 com.android.intentresolver/com.android.intentresolver.ChooserActivityLauncher} |
| 12 | Options, dice count and tab survive restart | ✅ | wheel: 🎡 Carol; dice: 🎲 4 + 3 + 2 = 9 |
| 13 | Russian UI | ✅ | title ok=True; coin=Решка; Решалка спора / 🔊 / 📤 Поделиться / Нажми на монетку или встряхни телефон / Решка / 🪙 Монетка / 🎲 Кубики / 🎡 Колесо / 🔮 Да/Нет |
| 14 | Hebrew UI (RTL) | ✅ | title ok=True; coin=עץ; מכריע ויכוחים / 🔊 / 📤 שיתוף / לחצו על המטבע או נערו את הטלפון / עץ / 🪙 מטבע / 🎲 קוביות / 🎡 גלגל / 🔮 כן/לא |
| 15 | Rapid taps and tab switching | ✅ | rapid taps on every page |
| 16 | No crashes in logcat | ✅ |  |
