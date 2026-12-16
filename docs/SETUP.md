# Setup

1. Back up the current README in `Amogh1087/Amogh1087`. This package replaces it.
2. Extract the profile ZIP and upload its **contents** to the repository root with Git so the hidden `.github` directory is included. Do not upload the ZIP file itself.
3. In repository Settings → Actions → General, ensure workflow permissions allow read and write access to repository contents.
4. In Actions, run **Update dashboard**, then **Update snake** manually.
5. Verify dashboard values as listed in `DASHBOARD.md` and confirm `assets/snake.svg` is generated.
6. Check the live profile on desktop and phone. Click every link, including LinkedIn and Email.
7. Turn on your OS reduced-motion setting and reload. Reduced-motion behaviour in GitHub README rendering has not been verified; the `<picture>` fallback is best-effort until tested on the live profile.

`preview.html` is a local approximation, not GitHub's renderer. Local tests cannot prove GitHub's SVG animation, `<picture>` media-query, or workflow behaviour.

The snake uses the third-party action `Platane/snk/svg-only@v3`. The version tag can move; review the action source and pin a verified commit SHA if you require immutable action references. The same applies to `actions/checkout@v6`.

Technology logos come from Simple Icons and Devicon. The logos remain trademarks of their owners.
