
<img src="demo2.png" alt="Youtube 4K/8K downloader" />

# Youtube 4K/8K Downloader

A simple Python downloader(Anti-bot detection) for YouTube 4K/8K video and high-quality MP3 audio. (2026)

## Features

- 💖 Download YouTube video up to 4K/8K when available.
- 😛 Download highest-quality audio as MP3.
- 🌼 Proxy support.
- 🤖 Cookie-based fallback for YouTube's latest bot checks （2026/08/23）.
- 🤏 Uses `pytubefix` by default, and automatically switches to `yt-dlp` when `youtube.com_cookies.txt` exists.
- 🍀 Friendly error messages for common YouTube blocking cases.

## What's New in v2.0.0

- Added `yt-dlp` backend for logged-in cookie downloads.
- Fixed recent YouTube bot / `Sign in to confirm you're not a bot` failures.
- Fixed `The page needs to be reloaded` by forcing the YouTube client:

```sh
youtube:player_client=default,-tv_downgraded,web_embedded
```

- Added Node.js JS challenge solving for yt-dlp.
- Added MP3 download option.

## Requirements

- Python 3.12+
- ffmpeg
- Node.js 22+ in `PATH`
- Python packages in `requirements.txt`

Install ffmpeg:

```sh
# macOS
brew install ffmpeg

# Windows
# Install ffmpeg and make sure ffmpeg.exe is in PATH.
```

Check Node.js:

```sh
node --version
```

Node.js is required because yt-dlp uses it to solve YouTube JS challenges.

## Installation

### uv

```sh
uv venv --python 3.12
uv pip install -r requirements.txt
uv run python main.py
```

### pip

```sh
python -m pip install -r requirements.txt
python main.py
```

## Usage

Run:

```sh
python main.py
```

Paste a YouTube URL.

If `youtube.com_cookies.txt` exists in the project root, the script uses `yt-dlp` and shows:

- available video resolutions;
- one `MP3` option for best audio.

Choose the number you want to download.

Output files are saved to:

```text
output/
```

## Proxy

Edit `PROXY` in `main.py`:

```python
PROXY = 'http://127.0.0.1:7890'
```

The script also sets:

```python
HTTP_PROXY
HTTPS_PROXY
```

This matters because pytubefix BotGuard and yt-dlp helper requests may not use Python's proxy dict alone.

## Cookies

If YouTube shows:

```text
Sign in to confirm you're not a bot
```

create a `youtube.com_cookies.txt` file from a browser where the video can play.

### How to create `youtube.com_cookies.txt`

1. Install **Get cookies.txt CLEAN**.
   - Chrome: https://chromewebstore.google.com/detail/get-cookiestxt-clean/ahmnmhfbokciafffnknlekllgcnafnie
   - Edge: search `Get cookies.txt CLEAN` in Edge Add-ons, or use any extension that exports Netscape-format cookies.
2. Open `https://www.youtube.com` in the same browser.
3. Log in with an account that can play the target video.
4. Open the target video and confirm it plays normally.
5. Click the extension icon.
6. Choose **Export** / **Export all cookies**.
7. Save or rename the exported file to:

```text
youtube.com_cookies.txt
```

8. Put the file in the project root, next to `main.py`:

```text
youtube_4k8k_downloader/
  main.py
  youtube.com_cookies.txt
```

The script detects this file automatically and switches to `yt-dlp`.

Equivalent yt-dlp command:

```sh
yt-dlp --cookies youtube.com_cookies.txt --proxy http://127.0.0.1:7890 --js-runtimes node --extractor-args "youtube:player_client=default,-tv_downgraded,web_embedded" URL
```

Cookie file should contain entries like:

```text
.youtube.com    TRUE    /    FALSE    1799468408    LOGIN_INFO    ...
.youtube.com    TRUE    /    TRUE     1788050411    SAPISID       ...
```

## Important Notes

- Do not commit `youtube.com_cookies.txt`.
- Cookies are account session credentials. Keep them private.
- Use a secondary Google account for downloading when possible.
- Avoid using your main Google account on dirty public VPN/proxy IPs; it may trigger account security checks or restrictions.
- If one account cannot play a video in browser, its cookie cannot download that video.
- Cookies may expire or be invalidated; re-export when failures return.
- Public VPN / shared proxy IPs may still be blocked by YouTube.
- Do not repeatedly retry at high frequency.

## Troubleshooting

### `The page needs to be reloaded`

Usually caused by YouTube's logged-in client behavior. v2.0.0 forces:

```text
default,-tv_downgraded,web_embedded
```

If it still happens:

```sh
python -m pip install -U "yt-dlp[default]"
node --version
```

Then refresh the video in browser and export a fresh cookie file.

### `Video unavailable`

The cookie account cannot access the video, or the video is blocked in the current region.

Open the video in browser with the same account and proxy. If browser cannot play it, the script cannot download it.

### `Sign in to confirm you're not a bot`

Your proxy/IP is blocked or the cookie is missing/invalid.

Use a fresh logged-in cookie file, or change the proxy exit IP.

### `n challenge solving failed`

Install the default yt-dlp dependency group and make sure Node.js is available:

```sh
python -m pip install -U "yt-dlp[default]"
node --version
```

## License

GPL-3.0.

This project is for learning and personal use. Please respect YouTube's terms and copyright rules.
