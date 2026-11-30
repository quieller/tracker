# CodeStreak

## Run it
1. Install Flask once:   pip install -r requirements.txt
2. Start it:             python app.py
3. Open:                 http://127.0.0.1:47821

## Run in the background (Windows)
1. Put the folder where it will stay.
2. Close any running app.py.
3. Run:  python startup.py install

Undo with `python startup.py remove`. If it doesn't work, check codestreak.log.
If you move the folder, run install again.

## Anti-cheat
Set PROJECT_FOLDERS in config.py. Then coding counts only when:
- a coding app is in front,
- you used the keyboard or mouse in the last 2 minutes, and
- real code changed in those folders, or you prompted an agent, in the last 10 minutes.

To check that your agent prompts are detected, run `python proof.py`, then send
a prompt. A "Detected:" line should appear.

Also: the goal is locked per day, and hand-edited database rows are ignored.
It can't stop someone who edits the code, changes the clock forward, or
copies in code they didn't write.

## Where to change things
| I want to...                          | File                 |
|---------------------------------------|----------------------|
| Change daily goal and extra goals     | the website          |
| Change coding apps, XP                | config.py            |
| Change colors and looks               | static/style.css     |
| Change page layout                    | templates/index.html |
| Change live updates / calendar        | static/script.js     |
| Add badges, change streak rules       | stats.py             |
| Change how apps are detected          | tracker.py           |

Restart app.py after editing Python files; refresh the page after the others.

## Good to know
- Data is saved in activity.db. Delete it to start over.
- Only app names and time are saved, only on your computer.
- VS Code Agent windows and Insiders/Exploration variants are recorded as VS Code.
- Time in a browser (even on coding sites) does not count as coding.
- Built for Windows. macOS and Linux (X11 + xdotool) are basic and untested.
