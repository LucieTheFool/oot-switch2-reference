# How to contribute

You can report a mistake, confirm a fact, or add something new. An [issue](https://github.com/LucieTheFool/oot-switch2-reference/issues) is enough; you do not need to write code.

## Report a mistake

Please send:

1. **Which fact**: the page and row, or the record id from [lookup](reference-index.md#look-something-up).
2. **Your game version and port**, for example 1.1.1 on Hookshot.
3. **What you did** in the game.
4. **What you saw**: the value before and after. A comparison of two saves is ideal; [`tools/save_diff.py`](save-diff-tool.md) makes one.

If you are not sure, send it anyway and say so. When two sources disagree, both are kept until one is shown to be wrong.

## What evidence each level needs

| Level | What it needs | Not enough |
|---|---|---|
| **confirmed** | Seen in the running game, or two saves from just before and just after | A name that fits; a value found in one finished save |
| **likely** | The game files say so, or the name and several saves agree | One save alone |
| **guess** | A reason, written down | A hunch without a reason |

- The game files show what is set up, not what happens in play. Facts read only from them are **likely** at most.
- A value in a save shows a state, not when or why it was set.
- A name that reproduces a key's hash proves the spelling, not the meaning. For a guessed name, say how you found it: short random names can match by chance.
- "Not known" is a useful answer. Do not fill a gap from the N64 or 3DS game.

More detail: [evidence rules](evidence-model.md).

## How your work is credited

- You are named with your finding, under the name or handle you choose.
- Findings from a project are credited to it with a link to the exact revision, in the dataset, the [index](reference-index.md) and [CREDITS](../CREDITS.md). Confirming someone's finding does not move the credit to us.
- Licences are respected. From projects with a GPL or AGPL licence, or none, we take facts only: no code, no text.
- Is a credit missing or wrong? Tell us and it will be corrected.

## Add a finding

1. Find the page and data file in the [README](../README.md#all-pages). For a new subject, [add a dataset](reference-index.md#add-a-dataset).
2. Give the fact a confidence level, one line of evidence and the game version.
3. If the data file has a generator (the index says so), change the generator, not the file.
4. Update the page, run the checks and add a line to the [CHANGELOG](../CHANGELOG.md).

**Please do not send** game files, keys, firmware, save files, memory dumps, decompiled code, or text and images from the game. Use your own words, and leave out real names and folder paths from your computer.

## Run the checks

You need Python 3.13. No game files are needed.

```
python -m pip install mmh3
python tools/build_reference_index.py
python tools/validate.py
python tools/check_source_registry.py
python -m unittest discover -s tools -p "test_*.py"
```

Set `PYTHONPATH` to the repository folder for the last one: `PYTHONPATH=.` in front of the command, or `$env:PYTHONPATH="."` before it in PowerShell. All of them must finish without an error. They also run on every pull request.
