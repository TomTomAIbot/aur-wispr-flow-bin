# wispr-flow-bin

Community [AUR package](https://aur.archlinux.org/packages/wispr-flow-bin) maintained by Snoopey for the [official Wispr Flow Linux app](https://docs.wisprflow.ai/articles/6059562140-install-wispr-flow-on-linux). Requires x86_64. The build downloads the proprietary AppImage directly from Wispr.

```sh
paru -S wispr-flow-bin
wispr-flow
```

If you previously used Wispr's shell installer, uninstall that copy first using its documented uninstall command. Its user-local launcher can override the system package. The unofficial AppImage and Hyprland packages also conflict with this package.

On Wayland, install XWayland. For automatic pasting outside GNOME, KDE, Pantheon and Budgie, install `wtype` and `wl-clipboard`. Select your microphone or use Auto-detect for the default input. Notetaker uses native Linux system audio. Avoid selecting an input that already mixes microphone and playback when recording both.

## Updates

The installed launcher uses the unmodified AppImage in `/usr/lib/wispr-flow`. Updates arrive through the normal AUR upgrade process, e.g. `paru -Syu`. The app's home-directory updater stays inactive.

GitHub Actions checks the stable Linux x64 feed every six hours at minute 23 UTC. The updater verifies Wispr's Ed25519 signature with pinned keys, rejects downgrades and same-version replacements, and opens a PR with the new version and SHA-256. A successful Arch build merges the tested commit. A second build on main publishes only PKGBUILD and .SRCINFO to the AUR. The separate publisher receives the AUR key only for that step.

Run **Propose stable release update** in Actions to check immediately. Run `python .github/scripts/update-release.py --self-test` for offline checks and `makepkg -s --check` to build locally. A key rotation, new asset naming scheme or changed desktop entry may require manual review.

## Validator

The repository-specific build and publish runners use the Compose project in `runner/` and dedicated state volumes. The builder uses the existing local GitHub runner distribution. Register each service once with a fresh registration token on stdin via `docker compose run --rm -T SERVICE --register`, then run `docker compose up -d`. Keep workflows restricted to trusted pushes and dispatches. Never run fork PR code on these runners.
