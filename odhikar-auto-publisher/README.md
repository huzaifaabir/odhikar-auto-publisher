# Odhikar News Auto Publisher

Windows desktop app for collecting the latest Odhikar News article, retrieving
its associated photocard, preparing a caption, and publishing to the Odhikar
News Facebook Page after explicit confirmation.

## User installation

Download `OdhikarNewsAutoPublisher_Setup.exe` from the GitHub Actions artifact.
Run the installer, keep the default options, and launch **Odhikar News Auto
Publisher** from the Desktop or Start Menu. To keep it on the Taskbar, launch
the app, right-click its Taskbar icon, and choose **Pin to taskbar**.

## Facebook login

Before the first Test Mode run, click **Connect Facebook** in the app. A browser
window opens with the app's own persistent profile. Log in there and select the
Odhikar News Page, then return to the app and confirm. The session is saved
locally for later runs. The app cannot directly reuse the login session inside
the separate Facebook Windows Store app, and it never asks for or stores the
Facebook password.

## Safety

- Test Mode is enabled by default. It checks the news, photocard, caption, and
  Facebook Page session, then stops without posting.
- Live publishing requires Test Mode to be turned off and a separate explicit
  confirmation dialog.
- The app checks the destination Page before opening the composer.
- An article already recorded as published is blocked from duplicate posting.
- If a comment fails after the post is published, the post is retained and
  must not be published again just to retry the comment.
- If the photocard control does not expose an identifiable image, the app
  stops rather than substituting the article's ordinary lead image.

## Developer build

The Windows installer is built by `.github/workflows/python-app.yml` on a
GitHub-hosted Windows runner. The workflow runs the automated tests, packages
the desktop app with PyInstaller, creates the Inno Setup installer, and uploads
`OdhikarNewsAutoPublisher_Setup` as a downloadable Actions artifact. Open the
repository's **Actions** tab, select the latest **Windows Installer Build** run,
and download the artifact from its Artifacts section. A Setup.exe is available
only after the workflow completes successfully.

## Current implementation notes

Photocard extraction uses a strict browser-based discovery flow and has not yet
been verified against a live article. Facebook automation uses accessible UI
controls and intentionally stops if controls are ambiguous. Both need a live
Windows run to verify against the current Odhikar News and Facebook interfaces.
