# Levant playlist

`levant.m3u` is a playlist of free Lebanese, Israeli and pan-Arab MBC channels from [iptv-org](https://github.com/iptv-org/iptv). It's for TVs that can't run the Levant TV Google TV app, like LG (webOS).

- `build_playlist.py` builds the playlist (Python standard library only).
- `.github/workflows/update.yml` rebuilds it every day on GitHub and saves it if anything changed. When iptv-org fixes a dead link, the playlist picks it up within a day.
- Groups: **Lebanon**, **Israel**, **MBC**. When a channel has more than one link, the extras are listed as "(backup 1)", "(backup 2)" and so on.

## One-time setup on GitHub
1. On github.com, create a new **public** repository called `levant-playlist`, with no README.
2. In Terminal:
   ```
   cd ~/Projects/levant-playlist
   mkdir -p .github/workflows && mv update.yml .github/workflows/
   git init -b main
   git add .
   git commit -m "Levant playlist"
   git remote add origin https://github.com/<your-username>/levant-playlist.git
   git push -u origin main
   ```
3. In the repo on GitHub, open **Settings → Actions → General → Workflow permissions** and choose **Read and write permissions**. This lets the daily job save updates.
4. Optional: open the **Actions** tab → **Update playlist** → **Run workflow** to check that it works.

## The link for the TV
```
https://raw.githubusercontent.com/<your-username>/levant-playlist/main/levant.m3u
```
Test it first in VLC on the Mac: **File → Open Network**, paste the link, then open the playlist with Cmd+L.

## On the LG TV
1. Open the **LG Content Store** and install an M3U / IPTV player app.
2. In the app, add a playlist by URL and enter the link above.

## Rebuild by hand
```
python3 build_playlist.py
```
