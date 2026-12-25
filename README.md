<div align="center">

<img src="https://raw.githubusercontent.com/cloakedkeys/OF-Scraper-Community/main/media/icon.png" alt="OF-Scraper-Community" width="140">

# OF-Scraper-Community

**Download what you're subscribed to on OnlyFans and Fansly, from the command line.**

The community-maintained edition of [datawhores/OF-Scraper](https://github.com/datawhores/OF-Scraper). Both projects share the same code and are released separately.

[![Latest release](https://img.shields.io/github/v/release/cloakedkeys/OF-Scraper-Community?label=release&color=00a8e8)](https://github.com/cloakedkeys/OF-Scraper-Community/releases/latest)
[![Tests](https://github.com/cloakedkeys/OF-Scraper-Community/actions/workflows/codecov.yml/badge.svg)](https://github.com/cloakedkeys/OF-Scraper-Community/actions/workflows/codecov.yml)
[![codecov](https://codecov.io/gh/cloakedkeys/OF-Scraper-Community/branch/main/graph/badge.svg)](https://codecov.io/gh/cloakedkeys/OF-Scraper-Community)
[![Python 3.11 to 3.15](https://img.shields.io/badge/python-3.11%20%E2%80%93%203.15-3776ab?logo=python&logoColor=white)](#install)
[![Docker](https://img.shields.io/badge/docker-ghcr.io-2496ed?logo=docker&logoColor=white)](https://github.com/cloakedkeys/OF-Scraper-Community/pkgs/container/of-scraper-community)
[![Docs](https://img.shields.io/badge/docs-gitbook-00a8e8?logo=gitbook&logoColor=white)](https://cloakedkeys.gitbook.io/ofsc)
[![License: GPL-3.0](https://img.shields.io/github/license/cloakedkeys/OF-Scraper-Community?color=lightgrey)](https://github.com/cloakedkeys/OF-Scraper-Community/blob/main/LICENSE)

[Install](#install) · [Getting started](#getting-started) · [Docs](https://cloakedkeys.gitbook.io/ofsc) · [FAQ](#faq) · [Reference](https://github.com/cloakedkeys/OF-Scraper-Community/blob/main/reference/README.md) · [Releases](https://github.com/cloakedkeys/OF-Scraper-Community/releases) · [Report a problem](#reporting-a-problem)

</div>

---

> **OF-Scraper can't get past paywalls.** You need a subscription to a creator, and you can only download what your account can already see.

## Features

Fixes and features go into both this repo and [datawhores/OF-Scraper](https://github.com/datawhores/OF-Scraper), so either one works. Highlights:

| | |
|---|---|
| 🔐 **DRM video** | Protected videos download and decrypt, with ffmpeg 6, 7 and 8+. |
| 🌐 **Fansly** | Posts, messages, purchases, labels (profile walls) and livestreams, alongside OnlyFans. `--user-list` and `--black-list` use your Fansly lists. |
| 🐍 **Python 3.11 to 3.15** | Tested in CI on the oldest and newest supported versions. |
| 🛠️ **Bug fixes** | Dozens of reported bugs fixed, with tests that guard them. See the [releases](https://github.com/cloakedkeys/OF-Scraper-Community/releases). |
| 📖 **Full reference** | Every command, option, setting and database table [documented](https://github.com/cloakedkeys/OF-Scraper-Community/blob/main/reference/README.md). |

## Install

This fork is on PyPI as **`ofscraper-community`**. The command is still `ofscraper`.

For a first install in order, ffmpeg and DRM key setup, updating, and going back to an earlier version, see the [install and update guide](INSTALL.md).

**Requirements:**
- Python 3.11 or higher.
- ffmpeg 6 or newer, only for protected (DRM) videos.

**With uv (recommended)**

```sh
uv tool install ofscraper-community
```

**With pipx**

```sh
pipx install ofscraper-community
```

**With pip**

```sh
pip install ofscraper-community
```

**Without Python:** download the Windows, macOS or Linux build from the [latest release](https://github.com/cloakedkeys/OF-Scraper-Community/releases/latest).

**Docker**

```sh
docker pull ghcr.io/cloakedkeys/of-scraper-community:latest
```

### Updating

Run the command that matches how you installed it:

```sh
uv tool upgrade ofscraper-community
pipx upgrade ofscraper-community
pip install -U ofscraper-community
```

### Installed as `ofscraper`?

[datawhores/OF-Scraper](https://github.com/datawhores/OF-Scraper) releases this same code to PyPI as `ofscraper`. The two packages are released separately, so either one can be a version ahead of the other for a while. Version 3.14.7 and older are from before the two shared their code, and lack these fixes.

- **To keep `ofscraper`:** update it with `uv tool upgrade ofscraper`, `pipx upgrade ofscraper`, or `pip install -U ofscraper`.
- **To switch to `ofscraper-community`:** both packages install the same `ofscraper` command, so keep only one:
  1. Uninstall `ofscraper` using the tool you installed it with:
     - **pip:** `pip uninstall ofscraper`
     - **uv** (including the fork installed from GitHub before it was on PyPI): `uv tool uninstall ofscraper`
     - **pipx:** `pipx uninstall ofscraper`
  2. Install `ofscraper-community` as above. If pip already has both, uninstall both first, then install `ofscraper-community` again.

### Unreleased changes

To get what's on `main` before it's released, install from this repo. To update, run the same command again.

```sh
uv tool install --force git+https://github.com/cloakedkeys/OF-Scraper-Community
pip install git+https://github.com/cloakedkeys/OF-Scraper-Community
```

## Getting started

Run `ofscraper` and follow the prompts. The first run asks for your auth details and creates a config file in `~/.config/ofscraper/`. The quickest way to log in is **Log In With Chrome** (or Edge, Brave, Firefox and others you have installed): it opens a browser window, you log in to OnlyFans and close the window, and the details are saved for you.

📖 **[Read the docs](https://cloakedkeys.gitbook.io/ofsc)** for setup, auth, config options, commands and the full [technical reference](https://cloakedkeys.gitbook.io/ofsc/reference-and-help/reference).

## Check table

The check table lists a creator's media so you can filter it, pick what you want and download only that. It's for OnlyFans only.

![The check table with made-up rows](https://raw.githubusercontent.com/cloakedkeys/OF-Scraper-Community/main/media/check_table.svg)

### Opening it

- **From the menu:** run `ofscraper`, choose **Perform Action(s)**, then **Browse and pick media (check table)**. Pick the creators, then the table: **Posts**, **Messages**, **Paid**, or **Stories**. When you close the table, any downloads you sent from it finish, then you're back at the menu.
- **From the command line:** run `ofscraper post_check`, `msg_check`, `paid_check`, or `story_check`, with `-u` (usernames, or links for `post_check` and `msg_check`) or `-f` (a file with one entry per line).

The menu uses the commands' defaults: a creator's saved post list when there is one, and for Posts the Timeline, Pinned, Archived, and Streams areas. To fetch a fresh list or pick other areas, use the command with `--force` or `--check-area`.

### Tabs

- **DataTable:** every media item, a page at a time. Click a column header to sort by it.
- **Cart:** what you've picked. The **Download Text** and **Text Only (Skip Media)** boxes apply to the next send.
- **Console:** the log, including download progress.

### Sidebars (DataTable tab)

- **Ctrl+S** opens the options sidebar with filters for: text, media ID, post ID, post media count, price, post date, length, downloaded, unlocked, media type, response type, download type, and username. Press **Filter** to apply them. **Clear Filters**, or the **Reset Filters** button, clears them.
- **Ctrl+D** opens the download sidebar to set the minimum and maximum file size to download. Changes apply right away.
- Press the same key again to close a sidebar.
- With a cell highlighted, press `;` or `'` to copy its value into that column's filter, then press **Filter** to apply it.

### Cart keys (DataTable tab)

These shortcuts work when both sidebars are closed:

| Key | Adds to the cart |
|---|---|
| `a` / `Shift+A` | This page / everything the filters show |
| `u` / `Shift+U` | Same, but each media item once |
| `e` / `Shift+E` | Same, but only media that isn't downloaded yet |

| Key | Removes from the cart |
|---|---|
| `c` / `Shift+C` | This page / everything the filters show |
| `x` | Everything |

- **Mouse:** click a row's **Download Cart** cell to add or remove it, or click the **Download Cart** header to add the page.
- **Cart tab:** click `[added]` to remove a row, press `c` to remove the page, or press `x` / `Shift+C` to empty the cart.

Locked media can't be added, by key or by mouse.

### Downloading

Press **>> Send Downloads to OF-Scraper** (on the DataTable or Cart tab). The table switches to the Console, and each row's **Download Cart** cell shows `[downloading]`, then `[downloaded]`, `[skipped]`, or `[failed]`. You can keep picking and send more while it downloads.

### Opening the download folder

- Press `o` (DataTable tab, sidebars closed) to open the highlighted row's folder. For a downloaded file, that opens the folder holding it, with the file selected where the file manager supports it. Otherwise it opens the creator's download folder.
- Click **Open Download Folder** to open the highlighted row's creator's download folder.

Press **Ctrl+Q** to close the table.

## FAQ

<details>
<summary><b>Auth keeps failing, or it says "Double check auth info"</b></summary>

- Copy every value (`sess`, `auth_id`, `x-bc`, `user_agent`) again from the same browser while you're logged in to OnlyFans. They expire when you log out.
- `user_agent` must match that browser exactly.
- Make sure you're on the latest version of this fork.
- To stop the auth prompt from looping, add `--auth-fail` and the run quits on an auth error instead.

</details>

<details>
<summary><b>"No accounts found during scan"</b></summary>

Usually an auth problem, so check the auth answer above first. Then check you have an active subscription to the model, and that you aren't filtering it out with options like `--expired-subscription`.

</details>

<details>
<summary><b>Protected videos don't download, or leave <code>.part</code> / <code>tempvid</code> files</b></summary>

These videos need a CDM to decrypt them.

- Set up `cdm_options` in your config. See the [CDM guide](https://cloakedkeys.gitbook.io/ofsc/setup/cdm-options).
- Install ffmpeg 6 or newer and put its full path in `binary_options` → `ffmpeg`.
- Paths copied with Windows' "Copy as path" (with quotes) work.

</details>

<details>
<summary><b>Files download fine but are counted as "failed"</b></summary>

Fixed in 3.15.0. This mostly happened when saving to a mapped or network drive. Update to the latest version.

</details>

<details>
<summary><b>Some messages or new posts are missing</b></summary>

A bug that skipped messages when using `--after` is fixed in 3.15.0. Update, then run again. To rescan a date range, add `--after YYYY-MM-DD`. Add `--force-all` as well if you want files you already have downloaded again.

</details>

<details>
<summary><b>Can I make it slower, to be easier on my account?</b></summary>

Set `OFSC_CAREFUL=true` before running. The scraper then makes fewer requests at once, waits longer between them, reads one page at a time and downloads at most 2 files at once. Scans take noticeably longer.

Some people have been asked by OnlyFans to verify their account after downloading a lot. Nobody outside OnlyFans knows what causes that, so it isn't known whether this setting helps. `--after`, or incremental downloads, also cuts the number of requests, because older posts aren't read again.

| Setting | Normally | With `OFSC_CAREFUL` |
|---|---|---|
| `OFSC_API_REQ_SEM_MAX`: requests at once | 12 | 2 |
| `OFSC_REASONABLE_MAX_PAGE`: parts a scan is split into | 50 | 1 |
| `OFSC_REASONABLE_MAX_PAGE_MESSAGES`: the same for messages | 80 | 1 |
| `OFSC_SESSION_MIN_SLEEP`: seconds between requests | 0.5 | 3 |
| `OFSC_RATE_LIMIT_NUM_TRIES`: tries when OnlyFans says to slow down | 8 | 3 |
| `performance_options.download_sems`: downloads at once | 6 | 2 at most |

Each can also be set by itself, and your own value is then used with `OFSC_CAREFUL` too. To allow more downloads at once with it, set `MAXFILE_SEMAPHORE`.

</details>

<details>
<summary><b>ffmpeg isn't found even though it's installed</b></summary>

Put the full path to the ffmpeg program in `binary_options` → `ffmpeg` in your config, for example `C:\ffmpeg\bin\ffmpeg.exe`. An empty setting means "not set".

</details>

<details>
<summary><b>It says to update to 3.14.7</b></summary>

3.14.7 is the last `ofscraper` release on PyPI from before the two projects shared their code. Version 3.15.0 and later no longer show that message. From 3.16.2 the update check looks up `ofscraper-community`; from 3.17.0 it looks up the package you installed (`ofscraper-community`, or `ofscraper`, which `datawhores/OF-Scraper` now publishes from the same code).

</details>

<details>
<summary><b>Two files saved with the same name overwrote each other</b></summary>

Newer versions save the second one as `name_<media_id>` instead. To recover files lost to this in older versions, see [Collision Recovery](https://github.com/cloakedkeys/OF-Scraper-Community/blob/main/COLLISION_RECOVERY.md).

</details>

## More features

- **Skip a model during `--scrape-paid`:** `--excluded-username` now works with `--scrape-paid`. Separate several names with commas.

  ```sh
  ofscraper --scrape-paid --excluded-username modelname,othermodel
  ```

- **Start the next daemon pass early (Docker/Linux):** while the daemon is waiting between passes, send `SIGUSR1`.

  ```sh
  docker kill --signal=SIGUSR1 <container>
  ```

- **Organize downloads in Stash:** copy each download's creator, date, caption and source into [Stash](https://stashapp.cc). See [Stash](https://github.com/cloakedkeys/OF-Scraper-Community/blob/main/STASH.md).
- **Keep the database in PostgreSQL:** as an option, one PostgreSQL database can replace the per-creator SQLite files. See [PostgreSQL](https://github.com/cloakedkeys/OF-Scraper-Community/blob/main/POSTGRESQL.md).
- **Record OnlyFans livestreams:** `--live` records the selected creators who are live now, and `--live-watch` keeps checking and records them as they go live. On OnlyFans it also listens for the site's own "stream started" event, so a recording can start sooner than the next check. OnlyFans streams are joined directly and saved as `.mp4` (ffmpeg needed), or as `.mkv` when the stream's video is VP8, under `OnlyFans/{username}/Livestreams/`. Nothing extra to install. Started from [cjb900](https://github.com/cjb900)'s Live Stream Monitor plugin. Each recorded stream's description, price, start and end times, length and view count are saved in the database, in the `livestreams` table.
- **Livestreams from the menu:** run `ofscraper` and choose **Livestreams: watch for and record**. It opens a dashboard that shows who is live and records them, for OnlyFans and Fansly; the same one opens with `ofscraper live_tui`. From there you can add or remove creators, stop or resume a recording and turn the chat on. Closing it with `q` finishes the recordings and brings you back to the menu.
- **Keep a livestream's chat:** add `--live-chat`. On OnlyFans the comments and the running total of the tips are saved as subtitles (`.srt`) beside the recording, so players such as VLC show them at the moment they were said, also after going back. That file is deleted after 7 days, by the next `--live` or `--live-watch` run. What was tipped and when, the tip goal's progress and the viewers per minute stay in the database, without names. It's read every 30 seconds without telling OnlyFans that you're watching, so who gave which tip isn't known. On Fansly the chat goes to a `.jsonl` file. Nothing is ever posted.
- **Keep noisy chats read:** `--live-watch --mark-read creator_a,creator_b` marks those OnlyFans creators' chats as read as their messages arrive, paid messages and tips included. Other chats aren't touched, and muted chats stay muted. To change who it's for without a restart, list them under `live_options.mark_read` in `config.json` instead.
- **Download new posts as they appear:** `--live-watch --download-new creator_a,creator_b` downloads those OnlyFans creators' new posts and messages within seconds to a minute of arriving, with your usual filters. This helps when a post is only open for a short time. Once an hour it also checks whether their locked posts have opened, for example when an account switches to a paid subscription, and downloads those. To add or remove creators without a restart, list them under `live_options.download_new` in `config.json` instead; the running watcher picks up a change within seconds.
- **Record Fansly livestreams:** `--live-watch` on a Fansly profile checks the followed creators who are live every 60 seconds, and also listens to Fansly's own live-event connection, the one the site keeps open, so a stream Fansly announces there is checked for at once.
- **Watch a livestream while it's recorded:** add `--live-view` to `--live`, `--live-watch` or `ofscraper live_tui`. Each stream opens in [VLC](https://www.videolan.org/vlc/), which has to be installed, a few seconds behind. To open just one, choose **Watch** in its row in the dashboard (`ofscraper live_tui`), or press `v`; it begins at about now, however long the recording has been running. It plays the recording itself, so it opens no second connection to the site, and pausing or closing VLC doesn't affect the recording. With `--live-chat` the newest comments are shown over the picture; VLC then opens about 12 seconds after the recording starts, so that each comment comes with its moment.
- **Check your library against the database:** find files the database says are downloaded but that are missing, empty or the wrong size, offline, and mark them to be downloaded again. See [Verify](https://github.com/cloakedkeys/OF-Scraper-Community/blob/main/VERIFY.md).
- **Something's wrong?** Run `ofscraper doctor`. It checks the config file, the auth file, ffmpeg, the key files, the save and temp folders, the free-space limit and the database setting in a few seconds, without logging in or changing anything, and says what to fix.
- **A run summary on your phone:** `--discord SUMMARY` sends one Discord message per run (or daemon pass) instead of log lines, for example `OnlyFans, main_profile: 12 creators, 47 new files (1.8 GB), 2 failed. Took 14 min.`, followed by a line per creator that got new files. The same summary reaches `post_script` as the `summary` key of its JSON input (`site`, `profile`, `started`, `finished`, `outcome`, `totals`, `creators`, `per_creator`), so a short script can forward it anywhere else. For example, to [ntfy](https://ntfy.sh):

  ```python
  #!/usr/bin/env python3
  import json, sys, urllib.request

  s = json.load(sys.stdin)["summary"] or {}
  d = s.get("totals", {}).get("downloads", {})
  new = d.get("videos", 0) + d.get("audios", 0) + d.get("photos", 0)
  text = f"{s.get('outcome')}: {new} new files, {d.get('failed', 0)} failed"
  urllib.request.urlopen("https://ntfy.sh/your-topic", data=text.encode())
  ```

- **Alerts when something needs you:** when the login is rejected, the free-space limit is reached, or a daemon pass fails, a short alert goes to Discord (at any `--discord` level except `OFF`) and to `alert_script` (`--alert-script`), which gets `kind`, `message`, `site` and `profile` as JSON. Each is sent when it starts and again when it's fixed, not on every pass. A login rejected partway through a run stops that pass with exit code 3.

- **See what a run would download first:** `--dry-run` with `--action download` scans as usual and reports, per creator and area, how many photos, videos and audio files a download would attempt, with a few of the paths they would be saved to. It downloads nothing and doesn't change the database, the cache or your files. It's handy for trying a filter, a new `dir_format` or `file_format`, or checking a new creator. `--dry-run-json FILE` also writes the report to a file as JSON. It doesn't work with PostgreSQL yet, with `--daemon`, `--live` or `--live-watch`, or with a subcommand such as `metadata` or `db`. A run that fails or is stopped part-way prints no report.

  ```sh
  ofscraper --action download -u modelname --dry-run
  ```

- **Move a creator's files after a rename:** move the files saved under a creator's old name to their current name's folder, and update the database to match. See [Moving files](https://github.com/cloakedkeys/OF-Scraper-Community/blob/main/MOVING_FILES.md).
- **Move over from OF-DL:** copy its download history into the scraper's databases, so that nothing is downloaded again. See [Importing from OF-DL](https://github.com/cloakedkeys/OF-Scraper-Community/blob/main/IMPORTING_OFDL.md).
- **Rename files after changing `file_format` or `dir_format`:** give the files already downloaded the names the new formats give, offline, and update the database to match. See [Renaming files](https://github.com/cloakedkeys/OF-Scraper-Community/blob/main/RENAMING_FILES.md).

## Exit codes and scheduled runs

OF-Scraper exits with a code that scripts, cron jobs and Task Scheduler can check. When more than one problem happens during a run, the most severe code wins:

| Code | Meaning |
|---|---|
| `0` | Everything ran. Skipped files are fine. |
| `2` | Usage error (command-line mistake, such as a `-u` name no creator has). Any of the codes below it wins over a `-u` name not found. |
| `4` | Partial: at least one creator, area or download failed. |
| `5` | Site unavailable (OnlyFans maintenance). Try again later. |
| `3` | Login failed (`--auth-fail` or an unreadable auth file). |
| `6` | Configuration error (unreadable config, or a configured database that can't be reached). |
| `1` | Unexpected error. |
| `130` | Interrupted with Ctrl+C. |

In `--daemon` mode, each pass logs its outcome and resets for the next pass; stopping the daemon with `SIGTERM` exits `0`. `--live-watch` and `--live` without the daemon also save the recordings first and exit `0`. Otherwise `SIGTERM` isn't caught: the signal ends the run, and a shell reports `143`.

**Docker restart policies:** a file or creator that keeps failing makes every run exit `4`. With `restart: on-failure` on a one-off run, Docker starts the container again straight after each run, so it loops without a pause. Run the container with `--daemon` and `restart: unless-stopped` instead: the daemon waits between passes, and a failed pass doesn't stop it.

Example cron job (every 3 hours, with `--auth-fail` so it never hangs waiting for a prompt):

```sh
0 */3 * * *  ofscraper --action download -u ALL -o all -p normal --no-rich --auth-fail || echo "ofscraper exited with status $?"
```

### Keep the livestream watcher running

`--live-watch` keeps running, so start it once and let Docker or systemd restart it. A cron job would start another copy each time. Log in first: with `--auth-fail` it quits instead of asking when the login doesn't work.

**Docker Compose:** use this `command` in the service, and add the other lines:

```yaml
    command: ["ofscraper", "--live-watch", "--auth-fail", "--no-rich", "-p", "normal"]
    restart: unless-stopped
    stop_grace_period: 1m # time to finish saving a recording
```

**Linux with systemd:** save this as `~/.config/systemd/user/ofscraper-watch.service`, with the path `which ofscraper` gives, then run the commands under it:

```ini
[Unit]
Description=OF-Scraper watcher

[Service]
ExecStart=%h/.local/bin/ofscraper --live-watch --auth-fail --no-rich -p normal
Restart=always
RestartSec=60
# a failed login needs you
RestartPreventExitStatus=3
KillMode=mixed

[Install]
WantedBy=default.target
```

```sh
systemctl --user daemon-reload
systemctl --user enable --now ofscraper-watch
loginctl enable-linger   # keeps it running after you log out
```

Add `--download-new creator_a,creator_b` to also download those creators' new posts as they appear, or `--daemon 180` with your usual options for a full scrape every 3 hours beside it.

## Reporting a problem

Open an issue [in this repo](https://github.com/cloakedkeys/OF-Scraper-Community/issues). Fixes made here go to datawhores/OF-Scraper too.

Include a debug log. Run with `--log debug`, then attach the newest file from `~/.config/ofscraper/logging/`. Check it for personal details before posting.

The GUI is a separate project: [cjb900/OF-Scraper-GUI](https://github.com/cjb900/OF-Scraper-GUI).

## Disclaimer

This tool isn't affiliated with, endorsed by or sponsored by OnlyFans or Fansly. All OnlyFans trademarks belong to Fenix International Limited. You use it at your own risk and are responsible for how you use it.

## Credits

OF-Scraper was created by [datawhores](https://github.com/datawhores) and its contributors. This fork builds on their work.

OnlyFans livestream recording is based on the Live Stream Monitor plugin by [cjb900](https://github.com/cjb900) ([OF-Scraper-GUI](https://github.com/cjb900/OF-Scraper-GUI)).
