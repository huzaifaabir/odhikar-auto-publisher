# Build and Test Report

## Verified in the development sandbox (Linux)
- Icon: `app_icon.ico` generated from the supplied logo, transparent background, 16–256 px.
- Unit tests: 17 pass (`tests.test_core`, `tests.test_pipeline`, `tests.test_gui_smoke`).
  - Parser against a fixture built from the live page's anchors.
  - SQLite duplicate prevention and comment-retry logic.
  - Pipeline safety: Test Mode never posts; cancel posts nothing; wrong page stops before posting;
    comment failure keeps post and does not republish; an unconfigured photocard stops publishing.
  - GUI builds and shows the publish button (under Xvfb).
- GUI screenshot checked: logo and title in the header, Test Mode switch, log panel.
- PyInstaller one-folder bundle builds (Linux) and includes `assets/` and `config/`.
- Frozen app starts its GUI (ran 12 seconds under Xvfb without crashing).
- `--install-browser` path runs the bundled Playwright driver. Chromium is pre-installed in this sandbox, so the call returned success legitimately. The check confirms the browser file exists rather than trusting the exit code.

## Not verified (requires your Windows PC or the CI runner)
- Live Odhikar News site: the sandbox cannot resolve `odhikar.news`.
- Photocard button mechanism: needs `probe_photocard.bat` on your PC.
- Facebook automation: needs a logged-in session and your confirmation. Nothing has been posted.
- Windows EXE, installer, Desktop/Start Menu shortcuts, Taskbar pin, uninstaller: must be built and tested on Windows (GitHub Actions workflow, then manual install test).
- Chromium download on a clean Windows machine.

## Known limitations
- The photocard downloader is intentionally not implemented until the probe is reviewed.
- Facebook selectors are intentionally empty; publishing is blocked until they are verified.
