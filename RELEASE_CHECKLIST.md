# TITAN Public Release v0.1 Checklist

- [ ] Confirm repository name and GitHub visibility.
- [ ] Confirm whether the Chinese longform article should retain first-person Kurt framing.
- [ ] Confirm visual asset license/usage notes.
- [ ] Run `python3 tests/test_public_package.py`.
- [ ] Search for secrets/absolute paths again before push.
- [ ] Confirm no `.env`, logs, memory DBs, session DBs, raw Telegram/private chat content, runner logs, raw image generations, prompt files, or reference photos are staged.
- [ ] If publishing code derived from Hermes Agent, keep `LICENSE` and `NOTICE.md`.
