![Video Studio — edit your footage in plain language with Codex](docs/cover.svg)

# Video Studio for Codex

Tell Codex what you want to make. Give it a folder of clips, a few photos or a voiceover. Get a playable edit and a project you can revise in conversation.

> “I filmed myself making a clay dish. Open with the finished piece, keep the moment the pattern comes off the stamp, and speed through the cleanup. Make it vertical and about 25 seconds.”

## Start here

Open **Codex on your computer** in a folder where you want to work. Copy this entire message into the chat. No need to download the repository or open a terminal.

```text
Install Video Studio from https://github.com/marco-perez/video-production
using $skill-installer and the skills/video-studio directory.
Read the installed SKILL.md and follow its first-use setup guide.
Check my computer, help install only missing essentials, and run the
local test. Use this workspace for my videos. Tell me where to put
my clips and help me make my first edit. Keep the explanation simple.
```

Codex may need permission to install software. If it asks you to reopen the app, return to the same folder and say **“Use $video-studio to finish setup and help me make my first video.”**

The setup test makes a one-second test clip and checks that it decodes. You can then put videos or photos in **Footage**, inspiration in **References** and music you can use in **Music**. Your edits go in **Exports**. Keep the **Projects** folder so you can change your mind later.

## What to try

| You have | Tell Codex |
| --- | --- |
| A long craft recording | “Find the moment the resin comes out of the mold. Show it first, then teach the steps in under a minute.” |
| A handful of everyday clips | “Make a quiet morning montage. Keep the birds and coffee sounds. No music or text.” |
| A voice memo and B-roll | “Match the shots to what I’m saying. Give me a first cut and a separate subtitle file.” |
| A reference you like | “Study the pacing and captions in References. Use only my own footage in the new edit.” |
| A nearly finished video | “Keep the cut and sound. Move the labels away from my hands and save a new version.” |

To teach it your taste, try **“Remember for craft tutorials that I like a two-second close-up at the end.”** The skill records standing preferences in your workspace’s `Preferences/style.md`. Keep different workspaces for separate preferences.

[More examples](skills/video-studio/references/examples.md) · [Setup and troubleshooting](skills/video-studio/references/setup.md) · [How the edit works](skills/video-studio/references/production.md)

## What runs where

- **Codex** reviews the available material and makes editorial decisions. Its reasoning can use hosted services. Your client’s permissions and data settings still apply.
- **Bundled Python tools** check the computer, organize folders, inspect footage, sample frames, assemble simple cuts from photos and clips, and verify the rendered file. They run locally. No API key or paid media service is needed for those tools.
- **Optional local transcription** uses faster-whisper with word timestamps and a reusable cache. Packages and models download separately. Complex captions, sound design, HDR and motion graphics need an appropriate additional workflow. HyperFrames and Blender are optional and are not bundled.
- **Your files** stay separate from the installation. The helpers do not publish videos. Keep your footage, transcripts and preferences out of public Git folders. Review a cut before sharing it.

Start with macOS, Python 3.10+ and a recent FFmpeg with ffprobe, libx264 and AAC. Linux has automated tests in this repository. Windows setup is experimental. Use a local Codex session with file and command access. A browser chat with no access to your files cannot edit them directly.

## Installation details

The [complete installable skill](skills/video-studio/SKILL.md) lives in one folder. For the direct installer, paste this into Codex.

```text
$skill-installer install https://github.com/marco-perez/video-production/tree/main/skills/video-studio
```

Then ask **“Use $video-studio to set up my workspace and run a test edit.”** See the [OpenAI skills repository](https://github.com/openai/skills) for installer background. To update, ask Codex to compare the installed version with this repository, back up local modifications, test the replacement separately and keep your workspace intact.

For development run `python3 -m unittest discover -s tests -v`. The tests use generated media in temporary folders. They do not need personal footage or a downloaded speech model.

This project is publicly viewable. No license has been added.
