from pytubefix import YouTube
from pytubefix.cli import on_progress

from rich.console import Console
from rich.table import Table

import os
import sys
import time
import subprocess
import ffmpeg
import datetime

# Windows consoles may default to GBK; non-ASCII titles can break rich output.
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

console = Console()


def PrintOK(text):
    console.log(f"[green]{text}")


def PrintInfo(text):
    console.log(f"[blue]{text}")


def PrintWarning(text):
    console.log(text, style="#EE9427")


def PrintRule(text):
    console.rule(f"[bold blue]{text}")


# console.print(
#     "[blue]Github URL: [green]https://github.com/12343954/youtube_4k8k_downloader")

print('')
console.print(
    "[bold blue]YOUTUBE [green]4K/8K [#EE9427]Downloader [white]v2.0.0")
print('')

# https://www.youtube.com/watch?v=tUjIwYeVlQc
url_4k = input('Enter a youtube url (prefer 4K or 8K): ')
if url_4k is None:
    url_4k = 'https://www.youtube.com/watch?v=R3GfuzLMPkA'

url_8k = 'https://www.youtube.com/watch?v=6I5nor_880M'

PROXY = 'http://192.168.1.244:7890'
PROXY = 'http://127.0.0.1:7890'
COOKIES_FILE = 'youtube.com_cookies.txt'

proxies = {
    # 'http': PROXY,
    'https': PROXY
}

# BotGuard may call googleapis from a bundled Node.js process.
# Python's proxies dict does not cover that, so set proxy environment variables too.
os.environ.setdefault('HTTP_PROXY', PROXY)
os.environ.setdefault('HTTPS_PROXY', PROXY)


def format_size(fmt):
    size = fmt.get('filesize') or fmt.get('filesize_approx') or 0
    return round(size / 1024 / 1024, 2) if size else 0


MP3_NORMAL_BITRATE = 128
MP3_BEST_BITRATE = 320


def estimate_mp3_size(duration, kbps):
    return round(duration * kbps * 1000 / 8 / 1024 / 1024, 2) if duration else 0


def download_with_ytdlp(url):
    try:
        import yt_dlp
        from yt_dlp.utils import DownloadError
    except ImportError:
        PrintWarning("yt-dlp is not installed. Run: python -m pip install -r requirements.txt")
        sys.exit(1)

    current_dir = os.getcwd()
    output_dir = os.path.join(current_dir, 'output')
    os.makedirs(output_dir, exist_ok=True)

    ydl_opts = {
        'cookiefile': COOKIES_FILE,
        'proxy': PROXY,
        'quiet': True,
        'no_warnings': True,
        'outtmpl': os.path.join(output_dir, '%(title)s.%(ext)s'),
        'merge_output_format': 'mp4',
        'retries': 3,
        'fragment_retries': 3,
        'js_runtimes': {'node': {}},
        'extractor_args': {
            'youtube': {
                'player_client': ['default', '-tv_downgraded', 'web_embedded'],
            },
        },
    }

    PrintInfo(f"Using yt-dlp with cookies: {COOKIES_FILE}")
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except DownloadError as e:
        msg = str(e)
        PrintWarning("[X] yt-dlp failed to read video info.")
        if "The page needs to be reloaded" in msg:
            PrintInfo("Reason: YouTube returned a reload-required risk/session state.")
            PrintInfo("Fix: open the video in browser with the same account and proxy, refresh it, confirm playback, then export youtube.com_cookies.txt again.")
            PrintInfo("If browser playback works but the script still fails, use cookies from another playable account or upgrade yt-dlp: python -m pip install -U yt-dlp")
        elif "Video unavailable" in msg:
            PrintInfo("Reason: the cookie account cannot access this video, or the video is unavailable in the current region.")
            PrintInfo("Fix: confirm the same account can play the video in browser, then export cookies again.")
        elif "Sign in to confirm" in msg or "not a bot" in msg:
            PrintInfo("Reason: YouTube still does not trust the current proxy/cookie session.")
            PrintInfo("Fix: export fresh logged-in cookies, or change the proxy exit IP.")
        else:
            PrintInfo(msg.splitlines()[0])
        sys.exit(1)

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Title", style="magenta")
    table.add_row(info.get('title') or 'Unknown')
    console.print(table)

    best_by_height = {}
    for fmt in info.get('formats', []):
        height = fmt.get('height')
        if not height or fmt.get('vcodec') == 'none':
            continue
        old = best_by_height.get(height)
        if old is None or (fmt.get('tbr') or 0) > (old.get('tbr') or 0):
            best_by_height[height] = fmt

    formats = [best_by_height[h] for h in sorted(best_by_height.keys(), reverse=True)]
    formats = [f for f in formats if f.get('height') in [4320, 2160, 1440, 1080, 720, 480, 360]]

    best_audio = None
    for fmt in info.get('formats', []):
        if fmt.get('vcodec') != 'none' or fmt.get('acodec') == 'none':
            continue
        if best_audio is None or (fmt.get('abr') or fmt.get('tbr') or 0) > (best_audio.get('abr') or best_audio.get('tbr') or 0):
            best_audio = fmt

    if not formats and not best_audio:
        PrintWarning("No downloadable video or audio formats found.")
        sys.exit(1)

    resolution_defs = [
        {"label": "8K", "resv": "4320p", "height": 4320},
        {"label": "4K", "resv": "2160p", "height": 2160},
        {"label": "2.5K", "resv": "1440p", "height": 1440},
        {"label": "2K", "resv": "1080p", "height": 1080},
        {"label": "1K", "resv": "720p", "height": 720},
        {"label": "DV", "resv": "480p", "height": 480},
        {"label": "CD", "resv": "360p", "height": 360},
    ]
    format_by_height = {fmt.get('height'): fmt for fmt in formats}

    table = Table(show_header=True, header_style="bold magenta")
    for item in resolution_defs:
        table.add_column(f'{item["label"]}/{item["resv"]}')
    if best_audio:
        table.add_column("MP3")

    status_row = []
    for item in resolution_defs:
        fmt = format_by_height.get(item["height"])
        if fmt:
            size = format_size(fmt)
            status_row.append(f'✅ {size} MB' if size else '✅ unknown')
        else:
            status_row.append('❌')

    download_options = []
    for item in resolution_defs:
        fmt = format_by_height.get(item["height"])
        if fmt:
            download_options.append({
                "type": "video",
                "label": item["label"],
                "value": item["resv"].upper(),
                "size": format_size(fmt),
                "format": fmt,
            })

    if best_audio:
        normal_size = estimate_mp3_size(info.get('duration'), MP3_NORMAL_BITRATE)
        best_size = estimate_mp3_size(info.get('duration'), MP3_BEST_BITRATE)
        status_row.append('✅')
        download_options.append({
            "type": "mp3",
            "label": "MP3",
            "value": f"{MP3_NORMAL_BITRATE}K",
            "bitrate": MP3_NORMAL_BITRATE,
            "size": normal_size,
            "format": best_audio,
        })
        download_options.append({
            "type": "mp3",
            "label": "MP3",
            "value": f"{MP3_BEST_BITRATE}K",
            "bitrate": MP3_BEST_BITRATE,
            "size": best_size,
            "format": best_audio,
        })

    table.add_row(*status_row)
    console.print(table)

    PrintWarning("Select a item to download(default is first item):")
    for i, item in enumerate(download_options, 1):
        size = f'{item["size"]} MB' if item["size"] else 'unknown'
        console.print(f'\t[blue]{i:>2}.  [green]{item["label"]:>5}  {item["value"]:>6}  {size:>10}')

    index = input('Your chose: ')
    valid_indexes = [str(i) for i in range(1, len(download_options) + 1)]
    if index not in valid_indexes:
        index = '1'
        PrintWarning("Using first item.")

    selected = download_options[int(index) - 1]
    if selected["type"] == "mp3":
        PrintRule(f'Downloading {selected["label"]} {selected["value"]} with yt-dlp ...')
        ydl_opts['format'] = 'bestaudio/best'
        ydl_opts['postprocessors'] = [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': str(selected["bitrate"]),
        }]
        ydl_opts['quiet'] = False
        ydl_opts['no_warnings'] = False
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
        except DownloadError as e:
            PrintWarning("[X] yt-dlp download failed.")
            PrintInfo(str(e).splitlines()[0])
            sys.exit(1)

        PrintOK('All Done !!!')
        sys.exit(0)

    fmt = selected["format"]
    format_id = fmt['format_id']
    PrintRule(f'Downloading {selected["label"]}/{selected["value"]} with yt-dlp ...')

    ydl_opts['format'] = f'{format_id}+bestaudio[ext=m4a]/bestaudio/best'
    ydl_opts['quiet'] = False
    ydl_opts['no_warnings'] = False
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
    except DownloadError as e:
        PrintWarning("[X] yt-dlp download failed.")
        PrintInfo(str(e).splitlines()[0])
        sys.exit(1)

    PrintOK('All Done !!!')
    sys.exit(0)


if os.path.exists(COOKIES_FILE):
    download_with_ytdlp(url_4k)

keys = [
    # "_monostate",
    "itag",
    "mime_type",
    "resolution",
    "fps",
    # "codecs",
    # "type",
    # "subtype",
    "video_codec",
    # "audio_codec",
    # "is_otf",
    "bitrate",
    # "_filesize",
    # "_filesize_kb",
    "_filesize_mb",
    # "_filesize_gb",
    # "is_dash",
    # "abr",
    # "_width",
    # "_height",
    # "is_3d",
    # "is_hdr",
    # "is_live",
    # "includes_multiple_audio_tracks",
    # "is_default_audio_track",
    # "audio_track_name",
    "url",
]

# Payload: {
#     serviceIntegrityDimensions: {
#         poToken: "MnQenNfHb5GLBh6kUYK8yaq-UhMBtrpjdlG668nFHu8CpDhsV2aAaU32sIbval9e4KUcX1nsQBbrKasXu0lYmIdhvz6E1ZOnQKGdK6TILzDZ2aqC9UDBx4wMDzIbxSlVpRqaKWa6dnIdxEFeeTHXkBRLhSP77Q=="
#     }
#     context: {
#         client: {
#             visitorData: "CgtpVXNqTE5LZDZONCjknK-6BjIKCgJISxIEGgAgGg%3D%3D"
#         }
#     }
# }

# client='WEB': the default ANDROID_VR client is often flagged as bot traffic.
# WEB uses the Innertube player API and pytubefix's built-in BotGuard to generate poToken.
def fetch_youtube(url, retries=3):
    last_status = None
    for attempt in range(1, retries + 1):
        kwargs = {
            'proxies': proxies,
            'on_progress_callback': on_progress,
            'client': 'WEB',
        }
        yt = YouTube(url, **kwargs)
        status = yt.vid_info.get('playabilityStatus', {})
        last_status = status.get('status')
        if 'videoDetails' in yt.vid_info and last_status == 'OK':
            return yt
        PrintWarning(f"Fetch attempt {attempt}/{retries} -> playability={last_status}, retrying...")
        time.sleep(2)
    reason = last_status or 'unknown (check network/proxy)'
    PrintWarning(f"[X] Failed to fetch video info: {reason}")
    PrintInfo("   Common cause: YouTube flagged the proxy IP, or BotGuard/Node did not use the proxy.")
    PrintInfo("   Fix: change proxy IP, or verify HTTP_PROXY/HTTPS_PROXY are set correctly. See README.")
    sys.exit(1)

yt = fetch_youtube(url_4k)
# yt = YouTube(url_8k, proxies=proxies, on_progress_callback=on_progress,
#             use_po_token=True)

# Info(f'\n\nTitle= {yt.title}\n')
# title = yt.title

table = Table(show_header=True, header_style="bold magenta")
table.add_column("Title", style="magenta")
table.add_row(yt.title)
console.print(table)
time.sleep(1)

# for key in yt.streams[0].__dict__.keys():print(key)
# time.sleep(1)

VDO_8K = VDO_4K = VDO_1440P = VDO_1080P = VDO_720P = VDO_480P = VDO_320P = False
RESOLUTIONS = [{"id": 0, "label": "8K", "resv": "4320p", "size": "0", "exist": "❌"},
               {"id": 1, "label": "4K", "resv": "2160p", "size": "0", "exist": "❌"},
               {"id": 2, "label": "2.5K", "resv": "1440p", "size": "0", "exist": "❌"},
               {"id": 3, "label": "2K", "resv": "1080p", "size": "0", "exist": "❌"},
               {"id": 4, "label": "1K", "resv": "720p", "size": "0", "exist": "❌"},
               {"id": 5, "label": "DV", "resv": "480p", "size": "0", "exist": "❌"},
               {"id": 6, "label": "CD", "resv": "320p", "size": "0", "exist": "❌"}]

# for k in ['4320p', '2160p', '1440p', '1080p', '720p']:
for i, k in enumerate(RESOLUTIONS):
    hd = yt.streams.filter(res=k["resv"]).first()
    if hd is None:
        # Warning(f'{k} ❌')
        if k["resv"] == RESOLUTIONS[0]["resv"]:
            VDO_8K = False
            RESOLUTIONS[0]["exist"] = "❌"
        elif k["resv"] == RESOLUTIONS[1]["resv"]:
            VDO_4K = False
            RESOLUTIONS[1]["exist"] = "❌"
        elif k["resv"] == RESOLUTIONS[2]["resv"]:
            VDO_1440P = False
            RESOLUTIONS[2]["exist"] = "❌"
        elif k["resv"] == RESOLUTIONS[3]["resv"]:
            VDO_1080P = False
            RESOLUTIONS[3]["exist"] = "❌"
        elif k["resv"] == RESOLUTIONS[4]["resv"]:
            VDO_720P = False
            RESOLUTIONS[4]["exist"] = "❌"
        elif k["resv"] == RESOLUTIONS[5]["resv"]:
            VDO_480P = False
            RESOLUTIONS[5]["exist"] = "❌"
        elif k["resv"] == RESOLUTIONS[6]["resv"]:
            VDO_320P = False
            RESOLUTIONS[6]["exist"] = "❌"
    else:
        # Info(f'{k} ✅ {str(getattr(hd, "_filesize_mb")): >10} MB')
        RESOLUTIONS[i]["size"] = str(getattr(hd, "_filesize_mb"))
        if k["resv"] == RESOLUTIONS[0]["resv"]:
            VDO_8K = True
            RESOLUTIONS[0]["exist"] = "✅"
        elif k["resv"] == RESOLUTIONS[1]["resv"]:
            VDO_4K = True
            RESOLUTIONS[1]["exist"] = "✅"
        elif k["resv"] == RESOLUTIONS[2]["resv"]:
            VDO_1440P = True
            RESOLUTIONS[2]["exist"] = "✅"
        elif k["resv"] == RESOLUTIONS[3]["resv"]:
            VDO_1080P = True
            RESOLUTIONS[3]["exist"] = "✅"
        elif k["resv"] == RESOLUTIONS[4]["resv"]:
            VDO_720P = True
            RESOLUTIONS[4]["exist"] = "✅"
        elif k["resv"] == RESOLUTIONS[5]["resv"]:
            VDO_480P = True
            RESOLUTIONS[5]["exist"] = "✅"
        elif k["resv"] == RESOLUTIONS[6]["resv"]:
            VDO_320P = True
            RESOLUTIONS[6]["exist"] = "✅"

table = Table(show_header=True, header_style="bold magenta")
# table.add_column(["8K", "4K", "2.5K", "2K"])
# table.add_row(*Resolutions)
# table.add_row(*['✅' if VDO_8K else '❌',
#                 '✅' if VDO_4K else '❌',
#                 '✅' if VDO_1440P else '❌',
#                 '✅' if VDO_1080P else '❌',])

for col in list(map(lambda x: f'{x["label"]}/{x["resv"]}', RESOLUTIONS)):
    table.add_column(col)

# table.add_row(*list(map(lambda x: x["resv"], RESOLUTIONS)))
table.add_row(
    *list(map(lambda x: "❌" if x["size"] == "0" else f'✅ {x["size"]} MB', RESOLUTIONS)))
console.print(table)
time.sleep(1)

list2 = list(filter(lambda x: x["size"] != "0", RESOLUTIONS))
# print("Select a item to download:\n", '\n'.join([f'\t{str(i+1)}. {x["label"]}/{x["resv"]}  {x["size"]}MB' for i, x in enumerate(list2)]))
PrintWarning("Select a item to download(default is first item):")

# PrintOK('\n'.join(
#     [f'\t{str(i+1)}. {x["label"]}/{x["resv"]}  {x["size"]} MB' for i, x in enumerate(list2)]))

for i, x in enumerate(list2):
    console.print(
        f"\t[blue]{str(i+1)}.  [green]{str(x["label"]).rjust(4)}/{str(x["resv"]).ljust(6)}  {x["size"]} MB")

index = input('Your chose: ')
if (index is None):
    index = 1
    PrintWarning("You input nothing, the first item will be downloaded!")
elif index not in [str(i + 1) for i, x in enumerate(list2)]:
    index = 1
    PrintWarning(
        "You entered the wrong option, the first item will be downloaded!")

select_item = list2[int(index) - 1]
PrintRule(
    f'✅ {index}. {select_item["label"]}/{select_item["resv"]}  {select_item["size"]} MB will be downloaded ... ✅')

# table = Table(show_header=True, header_style="bold magenta")
# for key in keys:
#     table.add_column(key)

# for idx, stream in enumerate(yt.streams.order_by('resolution').desc()):
#     row = tuple(map(lambda x: str(getattr(stream, x)), keys))
# table.add_row(*row)

# console.print(table)
time.sleep(1)

timestamp = datetime.datetime.now().timestamp()
current_dir = os.getcwd()
output_dir = os.path.join(current_dir, 'output')
temp_audio = f'temp_{timestamp}.mp3'
temp_video = f'temp_{timestamp}.mp4'
merge_file = f'_merge_{timestamp}.mp4'

opener = "open" if sys.platform == "darwin" else "xdg-open" if sys.platform == 'linux' else 'start'
# subprocess.call([opener, output_dir])

if os.path.exists(os.path.join(output_dir, f'{yt.title}.mp4')):
    os.remove(os.path.join(output_dir, f'{yt.title}.mp4'))
if os.path.exists(os.path.join(output_dir, temp_audio)):
    os.remove(os.path.join(output_dir, temp_audio))
if os.path.exists(os.path.join(output_dir, temp_video)):
    os.remove(os.path.join(output_dir, temp_video))


audioes = yt.streams.filter(
    only_audio=True, mime_type="audio/mp4").order_by("abr").desc()
audio = audioes.first()

PrintInfo(
    f'Step 1/3. Downloading audio file, size = {str(getattr(audio, "_filesize_mb"))} MB ...')
t = time.time()
audio.download(output_path=output_dir, filename=temp_audio, max_retries=3)
PrintOK(f'Step 1/3. Done, ETA= {time.time() - t:.8f}s')

# region //download the heightest resv
# if VDO_8K:
#     PrintInfo('8K Video downloading ...')
#     video = yt.streams.filter(res='4320p').first()
# elif not VDO_8K and VDO_4K:
#     PrintInfo('4K Video downloading ...')
#     video = yt.streams.filter(res='2160p').first()
# elif not VDO_8K and not VDO_4K and VDO_1440P:
#     PrintInfo('1440P Video downloading ...')
#     video = yt.streams.filter(res='1440p').first()
# elif not VDO_8K and not VDO_4K and not VDO_1440P and VDO_1080P:
#     PrintInfo('1080P Video downloading ...')
#     video = yt.streams.filter(res='1080p').first()
# elif not VDO_8K and not VDO_4K and not VDO_1440P and not VDO_1080P and VDO_720P:
#     PrintInfo('720P Video downloading ...')
#     video = yt.streams.filter(res='720p').first()
# elif not VDO_8K and not VDO_4K and not VDO_1440P and not VDO_1080P and not VDO_720P and VDO_480P:
#     PrintInfo('480P Video downloading ...')
#     video = yt.streams.filter(res='480p').first()
# elif not VDO_8K and not VDO_4K and not VDO_1440P and not VDO_1080P and not VDO_720P and not VDO_480P and VDO_320P:
#     PrintInfo('320P Video downloading ...')
#     video = yt.streams.filter(res='320p').first()
# else:
#     PrintWarning('❌ NO HD Video download!')
# endregion

PrintInfo(
    f'Step 2/3. Downloading {select_item["resv"]} video file, size = {select_item["size"]} MB ...')
video = yt.streams.filter(res=select_item["resv"]).first()

t = time.time()
video.download(output_path=output_dir, filename=temp_video, max_retries=3)
PrintOK(f'Step 2/3. Done, ETA= {time.time() - t:.8f}s')

probe = ffmpeg.probe(os.path.join(output_dir, temp_video))
info = probe['streams'][0]

fps = str(info['r_frame_rate']).split('/')[0]
# or
# fps = str(getattr(video, "fps"))

table = Table(show_header=True, header_style="bold magenta",
              title="Media Information")
table.add_column("FPS", style="magenta")
table.add_column("Encoder", style="magenta")
table.add_column("Resolution", style="magenta")
table.add_column("Ratio", style="magenta")
table.add_row(fps, info['codec_long_name'],
              f'{info['width']} x {info['height']}', info['display_aspect_ratio'])
console.print(table)
time.sleep(1)
# OK('video info:')
# Info(f'{'fps': >10} = {fps}')
# Info(f'{'encoder': >10} = {info['codec_long_name']}')
# Info(f'{'resolution': >10} = {info['width']} x {info['height']}')
# Info(f'{'ratio': >10} = {info['display_aspect_ratio']}')

# info
# ffmpeg -i temp1.mp4 -i temp1.mp3 -y -r 30 1.mp4
# ffmpeg -i temp1.mp4 -i temp1.mp3 -r 30 -vf yadif,format=yuv420p -force_key_frames "expr:gte(t,n_forced/2)" -c:v libx264 -crf 18 -bf 2 -c:a aac -q:a 1 -ac 2 -ar 48000 -use_editlist 0 -movflags +faststart out.mp4

# cmd = 'ffmpeg -i temp_vid.mp4 -i temp_voice.wav -c:v copy -c:a aac -strict experimental -strftime 1 ' + dt_file_name

PrintInfo('Step 3/3. Mergeing ...')
cmd = (' ').join(['ffmpeg',
                  '-i', os.path.join(output_dir, temp_video),
                  '-i', os.path.join(output_dir, temp_audio),
                  '-r', fps,
                  '-y',
                  os.path.join(output_dir, merge_file)
                  ])

t = time.time()
p = subprocess.Popen(cmd.split(),
                     stdin=subprocess.PIPE,
                     # creationflags=subprocess.CREATE_NO_WINDOW
                     )

p.wait()

os.rename(os.path.join(output_dir, merge_file),
          os.path.join(output_dir, f'{yt.title}.mp4'))

if os.path.exists(os.path.join(output_dir, temp_audio)):
    os.remove(os.path.join(output_dir, temp_audio))
if os.path.exists(os.path.join(output_dir, temp_video)):
    os.remove(os.path.join(output_dir, temp_video))

PrintOK('All Done !!!')
