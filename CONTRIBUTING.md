# Working together (you, your colleague, and the team sessions)

## Branch model

- **`main`** = this guide. It never holds project files. Change it only to keep the guide true (status, links).
- **One long-lived branch per project:** `AI-Robot`, `Clamp-Arm`, `ESP-Web-Apps`. Their names are part of the guide's
  links, so do not rename them without updating the main README.
- **Work branches** start from the project branch and are named `<Project>/<topic>`:
  - `AI-Robot/pico-failsafe-test`
  - `Clamp-Arm/v19-lighter-claws`
  - `ESP-Web-Apps/sequence-export`
  Merge back into the project branch when done, then delete the work branch.
- Automatic the team names (an earlier work branch) are fine for a short session, but say in the first commit which project it
  is for, and merge or delete it afterwards. Unlabeled branches are how this repository got confusing.
- A new project gets its own branch and a row in the main README table.

## Starting a the team session

Attach the repo, name the branch and the task: "On `AI-Robot`, add a test that the Pico stops after 250 ms without a
heartbeat." the team should read the branch's the project notes first (and this repo's the project notes on `main`).

For parallel CAD experiments, one branch per idea (`Clamp-Arm/exp-<idea>`), and merge only the winner.

## Commits and pull requests

- Say what changed: `Clamp-Arm: v19 lighter crab claw (-12% resin)`.
- If something was not run (tests, CAD build, hardware), say so.
- Never hand-edit generated files (see each branch's the project notes).
- Open a pull request into the project branch when you want a review.

## Staying in sync

```bash
git fetch origin
git switch -c AI-Robot/my-topic origin/AI-Robot
# work, commit
git push -u origin AI-Robot/my-topic
```
