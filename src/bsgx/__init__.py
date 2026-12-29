import os

# Claude Code keeps a transcript of every `claude -p` call, the picture in it: 204,686 of them were 141 GB by 2026-12-29.
# The replies are cached (vision.py), so none is kept. Set here and not in vision.py, whose code the kept placements go
# by (placed.py): a line there would have them all made again.
os.environ.setdefault("CLAUDE_CODE_SKIP_PROMPT_HISTORY", "1")
