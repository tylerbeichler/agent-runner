# T131 Run the G1 device check R34 skipped

R34 skipped this check because Goal G1 (scripture memorization app: ESV study bible with notes, mobile UX, backend with retention) is not agent-runner's goal. I checked again:

- agent-runner has no app and no devices; `run hosts` lists no other machines.
- The app is the sibling repo `/home/novictus/repos/scripture-memory` (Expo). It runs under its own runner with its own Goal line (Expo app for iPhone, Android and web), not G1. It has 0 open tasks. Its DONE list already covers the parts of G1 it took on (Expo scaffold T1, local gitignored ESV import F15, packs F27*, sync server F60).
- The one shared device here (`iphone15`) is iFizBox's test phone, not a scripture-memory device.

So the check cannot be run from this task: it would mean running another project's app on devices this project does not have, and judging it against a goal that project no longer uses. I did not touch scripture-memory and filed no "Goal G1:" tasks here (they would be work for a project that does not own it).

**Not verified**: G1 on any device. Why: the app and its devices belong to scripture-memory's own runner; agent-runner has neither. Next: if the person still wants G1 checked, file it in scripture-memory's runner against its current goal.
