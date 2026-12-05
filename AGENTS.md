# Project instructions

## Project context

Team Chronex is building Thermalguard, a hackathon prototype for local fall
detection. The system combines environmental sensing with motion data from a
wearable. Processing runs locally, and thermal data stays on the device.

- **Track 1 — Environmental sensing:** A Raythink EX100 thermal camera provides
  thermal images, and a LiDAR sensor provides spatial data. Estimate a person's
  location and infer their posture.
- **Track 2 — Wearable sensing (the project owner's track):** A BNO055 measures
  acceleration and orientation. An Arduino Nano ESP32 reads it over I²C. Develop
  the firmware in VS Code with PlatformIO and the Arduino framework. The first
  milestone is live readings over USB serial, followed by timestamped samples
  on the Pi and simple motion features: acceleration peaks, orientation changes,
  and stillness.
- **Shared Raspberry Pi 5:** Receive and time-align both sensor streams, combine
  the signals to flag a suspected fall locally, and pass the result to the
  dashboard, alarm, and notification components. Start with a simple rule-based
  baseline. Machine learning is a planned extension.

## Repository layout

Code is organized by track, so each one stays independently testable. Put new
code in the matching folder; do not mix tracks in one change.

- `wearable/` — Track 2: BNO055 motion firmware (Arduino Nano ESP32,
  PlatformIO).
- `environmental/` — Track 1: thermal camera + LiDAR sensing.
- `pi/` — Shared: time-aligns both streams on the Raspberry Pi 5, flags
  suspected falls, drives dashboard/alarm/notification.
- `docs/` — Shared: stream interface contracts (formats, units, timestamp
  semantics) both tracks agree on.
- `.github/CODEOWNERS` — maps each folder to its track owner for automatic PR
  review requests.

Each track folder has its own README.

## Development guidelines

- Keep both sensor tracks independently testable.
- Document stream interfaces, including data formats, units, and what each
  timestamp represents, including its clock source and time basis.
- Add only build and test commands that can be verified from the repository.
  No build or test commands are currently established in this repository.
- Treat this as a hackathon prototype. Do not claim validated fall-detection
  accuracy.

## Git conventions

- Use the personal GitHub account `ademragam` for this repository, not an SAP
  account. Commit author and committer email must be `a.ragam2007@gmail.com`.
  Configure this identity locally for this repository, without changing global
  Git settings.

- Create a new branch from the repository's default branch for every new
  feature before changing code. Do not develop features directly on the default
  branch.
- Name branches `<type>/<short-kebab-case-description>` using lowercase letters,
  numbers, and hyphens in the description. Use `feat` for features, `fix` for bug
  fixes, `docs` for documentation, `refactor` for refactoring, `test` for tests,
  and `chore` for maintenance. Examples: `feat/wearable-serial-readings`,
  `fix/sample-timestamps`, and `docs/sensor-interfaces`.
- Use Conventional Commits: `<type>[optional scope]: <description>`.
  Use the appropriate type, such as `feat`, `fix`, `docs`, `refactor`, `test`,
  `build`, `ci`, `perf`, `style`, or `chore`. Keep the description concise and
  in English. Examples: `feat(wearable): stream BNO055 readings over USB serial`
  and `docs: document sensor timestamp semantics`.
- Mark breaking changes with `!` before the colon or a
  `BREAKING CHANGE: <description>` footer.

## Pull requests

- Always open a pull request with a written description — never leave the body
  empty. Write it directly as part of opening the PR, without being asked.
- Write a clear title following the Conventional Commits format, the same as
  commit messages (for example `feat(wearable): stream BNO055 readings over USB
  serial`).
- In the description, summarize what changed and why, which sensor track it
  affects (Track 1, Track 2, or the shared Pi), and how it was tested or run.
  Note any follow-up work or known limitations.
- Keep descriptions concise and in English.
- After a pull request is merged or closed, delete its source branch on GitHub
  and locally. Preserve any unmerged work before deleting a branch from a
  closed, unmerged pull request.
