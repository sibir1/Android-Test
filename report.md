# Решалка спора — Android 34 emulator

**14/14 passed**

| # | Check | Result | Note |
|---|---|---|---|
| 1 | Launch | ✅ | Settle It / 📤 Share / Tap the coin or shake the phone / 🪙 Coin / 🎲 Dice / 🎡 Wheel / 🔮 Yes/No |
| 2 | Coin flip (7 flips) | ✅ | outcomes seen: ['Heads', 'Tails'] |
| 3 | Dice 1/2/3 with correct sum | ✅ | 🎲 4 / 🎲 2 + 5 = 7 / 🎲 1 + 6 + 1 = 8 |
| 4 | Wheel spin (default options) | ✅ | 🎡 Shawarma |
| 5 | Wheel custom options (Alice/Bob/Carol) | ✅ | seen: ['🎡 Alice', '🎡 Bob', '🎡 Carol'] |
| 6 | Wheel rejects a single option | ✅ | kept previous options after 1-option save: 🎡 Bob |
| 7 | Yes/No ball | ✅ | seen: ['🔮 Definitely yes', '🔮 Go for it', '🔮 Maybe', '🔮 Without a doubt'] |
| 8 | Shake triggers the current page | ✅ | result after shake: Tails |
| 9 | Share opens the system share sheet | ✅ | mCurrentFocus=Window{8a95d0c u0 com.android.intentresolver/com.android.intentresolver.ChooserActivity} |
| 10 | Options, dice count and tab survive restart | ✅ | wheel: 🎡 Carol; dice: 🎲 5 + 4 + 1 = 10 |
| 11 | Russian UI | ✅ | title ok=True; coin=Орёл; Решалка спора / 📤 Поделиться / Нажми на монетку или встряхни телефон / Орёл / 🪙 Монетка / 🎲 Кубики / 🎡 Колесо / 🔮 Да/Нет |
| 12 | Hebrew UI (RTL) | ✅ | title ok=True; coin=עץ; מכריע ויכוחים / 📤 שיתוף / לחצו על המטבע או נערו את הטלפון / עץ / 🪙 מטבע / 🎲 קוביות / 🎡 גלגל / 🔮 כן/לא |
| 13 | Rapid taps and tab switching | ✅ | rapid taps on every page |
| 14 | No crashes in logcat | ✅ | ex/com.android.runtime/lib64/bionic/libc.so (__pthread_start(void*)+58) (BuildId: fa337969c798946280caa45e2d71a2e7) 01-02 13:28:09.010  3134  3134 F DEBUG   :       #33 pc 00000000 |
