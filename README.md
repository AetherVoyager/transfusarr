<div align="center">
<img src="assets/logo.svg" width="96" alt="">

# Transfusarr

Grabs new releases from your trackers, seeds them for as long as the site asks, then makes room for the next one.

Named after what seeding is: taking some in and giving it back.

Written in [**Blood**](https://blood-lang.org), the language by [Anomaly](https://github.com/anomalyco/blood).

<img src="docs/dashboard.png" alt="Transfusarr's dashboard: a drop filled to this month's upload, then each downloader and tracker, the torrents and the latest activity">
</div>

> [!WARNING]
> Transfusarr is new, and Blood itself is an early pre-alpha. Start with grabbing and removing switched off, which is the default, and read what it would have done before you switch them on.

## What it does

- **Grabs fast.** Where a tracker announces on IRC or Matrix, it grabs within seconds. Everywhere else it checks the tracker's list every few minutes.
- **Protects your account.** A torrent goes only after the site's required seeding days, plus a safety margin you choose.
- **Stays within your plan.** Near your 30-day upload limit it stops grabbing and slows its own uploads. Slow torrents still count as seeding.
- **Patient with slow seedboxes.** A downloader that freezes on a busy disk is shown as slow, not as lost, and gets nothing new until it answers. You can also limit how many downloads run at once: releases over the limit wait up to a day for their turn, and a download that barely moves does not hold them up.
- **Watches the disk.** It never takes a release that would not fit.
- **Leaves your torrents alone.** It only touches what it added itself, marked with a tag (qBittorrent) or a label (Transmission, Deluge).
- **Shows what may go.** The Torrents page says how long each torrent still has to seed, and which ones have met their rule. It works like a torrent client: filter by state, tracker and downloader, search, sort by any column, and click a torrent for its details.
- **Shows what pays.** The Stats page compares how much upload each size and resolution earned.
- **Is small.** One program without a database, using about 13 MB of memory in our tests.

Check that your tracker allows automation before you use it.

### Downloaders

| Program | What it needs |
|---|---|
| qBittorrent | Its Web UI |
| Transmission 3.00 or later | Remote access (RPC). An address ending in `/rpc` is used as it is, for seedboxes that put it elsewhere |
| Deluge 2 or later | Its Web UI, and the Label plugin switched on |

You can add several, and choose for each tracker which one gets its torrents, or let it share them all: each release then goes to one of them, the one with the highest priority that has room. Those with the same priority take turns. If one is down, the others go on. The upload limits under General count all of them together, as for downloaders on one plan. A downloader with a plan of its own can get its own upload limit, and then no longer counts there. Transmission and Deluge were tested with versions 4.1.5 and 2.2.0 in containers, not yet on a real seedbox.

### Trackers

| Your tracker | How to add it |
|---|---|
| One of 69 built-in trackers | Pick it from the list and paste your API key |
| Another site that runs [UNIT3D](https://github.com/HDInnovations/UNIT3D) | Enter its address, your API key and the required seeding days |
| Anything else | Through [Prowlarr](https://prowlarr.com) or [Jackett](https://github.com/Jackett/Jackett): enter the tracker's Torznab feed and their API key |

Only a tracker marked "Tried with a real account" was tested for real, and only its connection. Always compare the seeding days with the site's own rules. A feed that states the required seeding time of a release is believed when it asks for more than your filter: that release is skipped.

### Announces

- **IRC** works for any tracker. For 28 of the built-in ones the server, channel and announcer are filled in; you add your nick and, if the site wants it, your NickServ password or IRC token. If an announce names the release's number, Transfusarr asks the tracker for exactly that one. Otherwise, and for feeds from Prowlarr or Jackett, it looks at the tracker's list right away, at most every 15 seconds.
- **Matrix** works for any tracker whose room is written by UNIT3D's chat bot. Each tracker has its own room and its own sign-in. For Blutopia the room is filled in.

The IRC server must offer TLS 1.3 with a valid certificate. Capybarabr, NordicQuality and SeedCore announce on a network that offers TLS 1.2 only, and Locadora without encryption, so these four are checked by their list. No tracker's IRC channel was tried with a real account yet.

| Filters | Releases |
|---|---|
| <img src="docs/filter.png" alt="Filter settings for one tracker"> | <img src="docs/releases.png" alt="List of releases with grabbed and skipped stamps"> |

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

You need [Blood 0.0.28](https://github.com/anomalyco/blood/releases/tag/v0.0.28), `clang` and `lld`.

```sh
blood test && blood build --release
sudo install -m 755 transfusarr /usr/local/bin/
sudo install -d /usr/local/share/transfusarr && sudo install -m 644 assets/* /usr/local/share/transfusarr/
sudo install -m 644 transfusarr.service /etc/systemd/system/
sudo systemctl enable --now transfusarr && journalctl -u transfusarr
```

## Set up

1. **Settings, Downloaders:** pick your torrent client and enter its address and login. It is tested, then added.
2. **Settings, Trackers:** pick your tracker and paste its API key. It is tested, then added.
3. **Filters:** what to grab. Check that the required seeding days match the site's rules.
4. **Settings, Announces** (optional): connect to your tracker's IRC channel, or to Matrix, which you approve in your own browser.
5. Watch the Releases page for a day, then switch on **Grab** and **Remove** under Settings.

### When a torrent is removed

| Rule | It goes when |
|---|---|
| The days are done (default) | it was seeded for the required days plus the extra hours |
| The days or the ratio are done | either is reached. Many sites still warn you if the days are missing |
| The days and the ratio are done | both are reached |

A finished torrent also waits until the tracker counts at least one more seeder besides you, so Transfusarr never lets one die. The count comes from the downloader, which refreshes it with each announce to the tracker. If it is not known, the torrent stays.

A download stuck for 72 hours with less than 5% fetched is also removed. **Keep** on the Torrents page protects a torrent from all of this.

## Security

- There is one account. Nobody can create it without the setup code from the log.
- Passwords are hashed with PBKDF2-HMAC-SHA256 (600,000 rounds). That and HTTPS to other servers use AWS-LC, Amazon's cryptography library, through Blood's own bindings. Those bindings have not been audited.
- After five wrong tries, signing in pauses for 30 seconds or longer.
- Saved passwords and tokens are never sent back to the browser. They are stored unencrypted in `config.json`, readable only by Transfusarr's user.
- Transfusarr speaks plain HTTP and listens on this machine only. To reach it from elsewhere, use a VPN or a reverse proxy with HTTPS.

Forgot the password? Run `transfusarr reset-login` in its data folder (with Docker: `docker compose exec transfusarr transfusarr reset-login`), restart it, and use the new code from the log.

## Monitoring

`transfusarr health`, run in the data folder, prints one line and exits with 0 (fine), 1 (warning) or 2 (broken). The Docker health check uses it.

## Credits

- [**Blood**](https://blood-lang.org) by Anomaly (MIT): the language, its web server and its HTTPS client. Transfusarr's look is a tribute to its website. Transfusarr is not made or endorsed by Anomaly.
- [Open Mono](assets/OpenMono-OFL.txt) and [Anton](assets/anton-OFL.txt), both under the SIL Open Font License.
- [autobrr](https://autobrr.com), whose clear layout showed what a tool like this needs.

Details are in [THIRD-PARTY.md](THIRD-PARTY.md). Transfusarr itself is under the [MIT License](LICENSE).
