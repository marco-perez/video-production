# Video Studio repository

For an installation request follow README.md and install only skills/video-studio. The user may want help installing a skill without contributing changes to this repository. Resolve the installed path, read its SKILL.md and follow references/setup.md. Use a separate workspace for personal data. Leave unrelated installed skills alone.

For development keep runtime files inside skills/video-studio. Avoid machine-specific paths or assumptions about private tools. Run `python3 -m unittest discover -s tests -v` with FFmpeg and ffprobe installed. Use synthetic, temporary inputs. Review git status and staged changes for secrets, local paths and media before publication. Keep changes local unless the user requests publishing.
