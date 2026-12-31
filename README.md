<div align="center">
<img src="assets/logo.svg" width="96" alt="">

# Transfusarr

Grabs new releases from your UNIT3D tracker within seconds, seeds them for as long as the site asks, then makes room for the next one.

Named after what seeding is: taking some in and giving it back.

Written in [**Blood**](https://blood-lang.org), the language by [Anomaly](https://github.com/anomalyco/blood).

<img src="docs/dashboard.jpg" alt="Transfusarr's dashboard: a drop filled to this month's upload, and the torrents being seeded">
</div>

> [!WARNING]
> Transfusarr is new, and Blood itself is an early pre-alpha. Start with grabbing and removing switched off, which is the default, and read what it would have done before you switch them on.

## What it does

- **Grabs fast.** It listens to a tracker's announce room on Matrix and checks the tracker's list as a backup.
- **Protects your account.** A torrent goes only after the site's required seeding days, plus a safety margin you choose.
- **Stays within your plan.** Near your 30-day upload limit it stops grabbing and slows its own uploads. Slow torrents still count as seeding.
- **Watches the disk.** It never takes a release that would not fit.
- **Leaves your torrents alone.** It only touches what it added itself, marked with the tag `transfusarr` in qBittorrent.
- **Shows what pays.** The Stats page compares how much upload each size and resolution earned.
- **Is small.** One program without a database, using about 11 MB of memory in our tests.

It works with one torrent client, qBittorrent, and with trackers that run [UNIT3D](https://github.com/HDInnovations/UNIT3D). Check that your tracker allows automation before you use it.

| Filters | Releases |
|---|---|
| <img src="docs/filter.jpg" alt="Filter settings for one tracker"> | <img src="docs/releases.jpg" alt="List of releases with grabbed and skipped stamps"> |

## Install

### Docker

```sh
mkdir -p transfusarr/data && cd transfusarr
curl -O https://raw.githubusercontent.com/AetherVoyager/transfusarr/main/docker-compose.yml
sudo chown 1000:1000 data
docker compose up -d
docker compose logs transfusarr
```

The log shows a **setup code**. Open http://127.0.0.1:7475, enter the code and choose your login.

### From source (Linux)

You need [Blood 0.0.27](https://github.com/anomalyco/blood/releases/tag/v0.0.27), `clang`, `lld` and the OpenSSL headers (`libssl-dev`).

```sh
blood test && blood build --release
sudo install -m 755 transfusarr /usr/local/bin/
sudo install -d /usr/local/share/transfusarr && sudo install -m 644 assets/* /usr/local/share/transfusarr/
sudo install -m 644 transfusarr.service /etc/systemd/system/
sudo systemctl enable --now transfusarr && journalctl -u transfusarr
```

## Set up

1. **Settings, qBittorrent:** address, user and password of its Web UI.
2. **Settings, Trackers:** add your tracker and its API token.
3. **Filters:** what to grab, and the site's required seeding days. A tracker cannot be switched on without them.
4. **Settings, Announces** (optional): connect Matrix. You approve it in your own browser.
5. Watch the Releases page for a day, then switch on **Grab** and **Remove** under Settings.

### When a torrent is removed

| Rule | It goes when |
|---|---|
| The days are done (default) | it was seeded for the required days plus the extra hours |
| The days or the ratio are done | either is reached. Many sites still warn you if the days are missing |
| The days and the ratio are done | both are reached |

A download stuck for 72 hours with less than 5% fetched is also removed. **Keep** on the dashboard protects a torrent from all of this.

## Security

- There is one account. Nobody can create it without the setup code from the log.
- Passwords are hashed with PBKDF2-HMAC-SHA256 (600,000 rounds). That and HTTPS to other servers use OpenSSL, because Blood's own cryptography is not audited yet.
- After five wrong tries, signing in pauses for 30 seconds or longer.
- Saved passwords and tokens are never sent back to the browser. They are stored unencrypted in `config.json`, readable only by Transfusarr's user.
- Transfusarr speaks plain HTTP and listens on this machine only. To reach it from elsewhere, use a VPN or a reverse proxy with HTTPS.

Forgot the password? Run `transfusarr reset-login` in its data folder (with Docker: `docker compose exec transfusarr transfusarr reset-login`), restart it, and use the new code from the log.

## Monitoring

`transfusarr health`, run in the data folder, prints one line and exits with 0 (fine), 1 (warning) or 2 (broken). The Docker health check uses it.

## Try it without a tracker

`tests/demo.py` and `tests/matrix.py` imitate a tracker, qBittorrent and an announce room. The screenshots above come from them.

## Credits

- [**Blood**](https://blood-lang.org) by Anomaly (MIT): the language, its web server and its HTTPS client. Transfusarr's look is a tribute to its website. Transfusarr is not made or endorsed by Anomaly.
- [Open Mono](assets/OpenMono-OFL.txt) and [Anton](assets/anton-OFL.txt), both under the SIL Open Font License.
- [autobrr](https://autobrr.com), whose clear layout showed what a tool like this needs.

Details are in [THIRD-PARTY.md](THIRD-PARTY.md). Transfusarr itself is under the [MIT License](LICENSE).
