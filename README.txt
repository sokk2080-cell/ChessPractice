OFFLINE CHESS ASSISTANT V9 — Windows / permitted practice only

1. Extract the entire ZIP into a new folder. Run install.bat once, then start.bat.
2. Select your Stockfish executable. Select the entire board on the screenshot.
3. For initial calibration, a fresh board is easiest. If calibration is ambiguous,
   the visual editor opens instead of requiring a new game.
4. Select your playing color (Auto means the color at the bottom of the board).
   This is independent of the actual turn.
5. Start / resume. The evaluation is from White's perspective.

RECOVER MID-GAME
Click Verify / reconnect if the program cannot confirm the position. It displays
an actual screenshot alongside an editable board. The right board is prefilled
from the saved recognition templates, if available. Compare every square; select
an appropriate piece (or the dot for empty) and click any incorrect squares.
Choose actual side to move. Set castling rights only if known (K,Q for White;
k,q for Black); set the en passant target if applicable. Confirm to resume.
This retrains the visible pieces from your verified screenshot. No restart is
required. Unknown castling/en passant rights are omitted; repetition and halfmove
history reset. For complete game history import a PGN; exact FEN preserves its
recorded fields but does not restore repetition history. A screenshot cannot
reveal all those details reliably.

Relocate board if the browser window moves/resizes; keep the program window away
from the board. Load saved calibration when the theme is unchanged. Choose
Select board / calibrate if the piece design changes. The arrow remains hidden
when the position is uncertain. Automatic tracking continues retrying. Extremely
fast moves, animations and unfamiliar designs can still require correction.

V9 differences: last verified frame anchors unchanged tiles; only confidently
matched new observations update templates. Mid-game partial templates supported.
The prior V8 legal tracking, evaluation bar, overlay and orientation logic remain.

Tests: run test.bat on Windows after installing dependencies. TEST_RESULTS.txt
records the actual tests executed during creation. Cropped board-only screenshot
fixtures are included for reproducibility. The live Windows overlay, Stockfish
and python-chess integration tests were not run in the creation environment.
