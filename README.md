# ChessPractice

Open-source Windows chess training and position analysis software for offline practice and permitted training environments. ChessPractice combines screenshot-based board recognition with Stockfish analysis.

![Platform](https://img.shields.io/badge/platform-Windows-blue) ![Language](https://img.shields.io/badge/language-Python-blue) ![License](https://img.shields.io/badge/license-GPL--3.0-green)

## Features

- Screenshot-based chessboard and piece recognition.
- Stockfish engine integration and evaluation bar.
- Support for both board orientations.
- Position tracking with uncertainty detection and manual verification.
- Saved recognition templates and recalibration.
- FEN and PGN import for position and game analysis.

## Getting started

Requirements: Windows, Python with the `py` launcher, and a compatible [Stockfish executable](https://stockfishchess.org/download/).

1. [Download the source ZIP](https://github.com/sokk2080-cell/ChessPractice/archive/refs/heads/main.zip) and extract it.
2. Run `install.bat` to install Python dependencies (`python-chess`, `Pillow`, and `NumPy`).
3. Run `start.bat` and select your Stockfish executable.
4. Follow the board calibration instructions for an offline or otherwise permitted practice position.

See [the detailed user guide](README.txt) for calibration, position verification and troubleshooting.

## Testing and limitations

Run `test.bat` after installing dependencies. The recorded development test run reports 29 passed tests and one skipped test. See [TEST_RESULTS.txt](TEST_RESULTS.txt) for details. Full Stockfish integration, live Windows GUI and legal-game integration were not tested in that environment. Screenshot recognition may require manual correction; some screenshot fixtures referenced in the test report are not present in the published file listing.

## Responsible use

Use ChessPractice for offline training, post-game analysis or environments that explicitly permit engine assistance. Do not use it to obtain unauthorized assistance in competitive games.

## Contributing

Bug reports, reproducible test cases, documentation improvements and pull requests are welcome. When reporting an issue, include your Windows and Python versions, steps to reproduce it and relevant error messages. Remove private information from screenshots and logs.

[Report an issue](https://github.com/sokk2080-cell/ChessPractice/issues)

## License

This repository is licensed under [GNU GPL v3.0](LICENSE). Third-party dependencies retain their respective licenses.
