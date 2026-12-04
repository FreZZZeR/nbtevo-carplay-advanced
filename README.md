# nbtevo-carplay-advanced

Apple CarPlay add-ons for the BMW / MINI **NBT Evo** head unit (iDrive 5 and iDrive 6): a **CarPlay Advanced Settings** menu in
Media/Radio, and the iPhone's **turn-by-turn directions in the cluster and the head-up display**.

It is an HMI plugin plus a few small libraries that hook into the head unit's own processes at run time. Apart from one line added
to the boot script, no system file is replaced or patched on disk, and one installer script puts it on (and takes it off) over the car's ENET connection, with backups of everything
it touches.

> **Disclaimer.** This project is for **educational purposes only**. Run it only on a car you own, at your own risk: you alone are
> responsible for whatever it does to your head unit, your car and its warranty, and for using it in line with the law where you
> drive. Never operate it while driving. It comes with no warranty of any kind (see [LICENSE](LICENSE)).

## What it does

### On iDrive 5: the CarPlay Advanced Settings menu

iDrive 5 HMIs give CarPlay a slot next to a side panel and send it only the knob's rotation and press. The menu plugin adds what
iDrive 6 has natively, and a bit more:

- **Full-screen CarPlay**: CarPlay over the whole display, without the side panel. MINI: the iPhone renders 1184 x 480 on the
  8.8" (tested in a car). BMW, BMW i and Rolls-Royce: 1440 x 540 on the 10.25", 1280 x 480 on the 8.8". Full-screen CarPlay
  has also been tested on a BMW F30 (ID5 1803, Build 66); other BMW, BMW i and Rolls-Royce configurations remain untested.
- **iDrive control**
  - **Knob tilts**: up / down / left / right move the CarPlay focus; a held tilt repeats.
  - **Touchpad**: the iDrive controller's touch surface as CarPlay's own touchpad. One finger scrolls, a tap selects
    (*Tap touchpad as click*), sensitivity Low / Medium / High, and *Two fingers tap to back* (two-finger slides also move the
    focus).
  - **Rotation as zoom**: turning the knob zooms the map (Apple Maps; Google Maps ignores it).
- **CarPlay directions in HUD**, **HUD effects** and **Car and HUD type** (below).
- **Restart CarPlay**: ends the running CarPlay session so that a fresh one starts (the HUD settings apply without a reboot; Android
  Auto and the rest of the head unit are not touched). It goes to the home screen first, so CarPlay comes back over the home
  screen, not over this menu (1.5.1, #51).
- **Restart to apply**: most switches take effect after a restart of the head unit; this does it from the menu.
- A **safe mode**: after three failed boots in a row with the plugin, nothing is applied until you choose Restart to apply; three more
  disable the plugin.

The menu:

```
Media/Radio > CarPlay Advanced Settings
  Full-screen CarPlay
  CarPlay directions in HUD
  HUD effects >        Effect colour > (Orange, Grey, Black) / Fill toward the turn / Blink near the turn / HUD debug log
  Car and HUD type >   Automatic / BMW 6WA cluster / BMW 6WB cluster / BMW 6WB cluster + HUD / BMW 6WB, HUD only / MINI
  Restart CarPlay
  iDrive control >     Enable knob tilts
                       Touchpad >   Enable touchpad / Tap touchpad as click / Touchpad sensitivity > (Low, Medium, High)
                                    / Two fingers tap to back
                       Enable rotation as zoom
  Restart to apply
```

On iDrive 6 the HMI already does full screen, knob tilts and the touchpad (when the car is coded for it), so there the installer
puts on the turn-by-turn part by default (`--hud`), with a **HUD-only menu** in the same place in Media/Radio:

```
Media/Radio > CarPlay Advanced Settings
  CarPlay directions in HUD
  HUD effects >        Effect colour > (Orange, Grey, Black) / Fill toward the turn / Blink near the turn / HUD debug log
  Car and HUD type >   Automatic / BMW 6WA cluster / BMW 6WB cluster / BMW 6WB cluster + HUD / BMW 6WB, HUD only / MINI
  Restart CarPlay
  iDrive control >     Touchpad >   Enable touchpad / Touchpad sensitivity > (Low, Medium, High)      (iDrive 6)
  Restart to apply
```

It changes nothing in the HMI itself, and its HUD switches apply at the next CarPlay connection (or *Restart CarPlay*). The HMI shows
it only when the car is coded for apps (A4A); without that the directions still work, with their default settings. `--full` installs
the whole menu instead (not tried on iDrive 6 in a car).

**The touchpad on iDrive 6** (issue #29): the HMI passes the controller's touchpad to CarPlay itself, but on some software
Connectivity's `carplay.ini` has no touchpad section and no coding adds one, so the touchpad does nothing in CarPlay. *Enable
touchpad* in the HUD-only menu writes a copy of that file with the section, which the plugin's boot script puts in place of the
original at the next start; *Restart to apply* does that restart. Switching it off removes the copy again. The sensitivity is the
size the iPhone is told (Low 100 mm, Medium 175, High 250: the higher, the further a slide moves). On iDrive 5 the touchpad needs the
full install.

### On iDrive 5 and 6: CarPlay turn-by-turn in the cluster and the HUD

The plugin reads the guidance the iPhone sends to the car (the maneuver, the distance, the street, the lanes) and shows it where the
BMW navigation would. How it gets there depends on the car's cluster; the installer finds out which one the car has.

| | F-series (MOST cluster, e.g. MINI F54/F55/F56, BMW 6WA and 6WB clusters, analog clusters with a HUD) | G-series and J29 (Ethernet KOMBI) |
|---|---|---|
| Who draws | **We do.** The plugin draws every picture itself, polygon by polygon, on the cluster's `HUDTerminal` over MOST. | **The car does.** The plugin sends the route data to the KOMBI's own guidance service (SOME/IP), and the cluster and the HUD draw it with their own graphics. |
| Pictures | Mapbox's maneuver and lane drawings, turned into HUD polygons (previews below). | The car's own arrows, distance and lane row. |
| Status | **Tested in a car.** MINI F54 (HMI 1703): pictures, distance, street, HUD effects, lanes. BMW F30 (NBT Evo ID5 1803, Build 66): maneuver arrow, distance, street and day/night HUD effects; v1.3.0 automatic fitting to the 126×77 picture buffer was visually verified without `hud_box` or `hud_hide`, with no stray distance bar. | **Not tested in a car.** A port of NBT-AAD's car-verified KOMBI stack (see Credits), checked against a fake KOMBI only. |

**On the MOST cluster** the plugin takes the cluster's own handles from the BMW navigation's set-up at start (they differ between
clusters: an F25 X3 has its texts elsewhere than a MINI), asks the cluster how big its picture area is and fits the arrow into it,
and also draws on a second HUDTerminal (82/02) when the navigation uses one. Distances keep their decimal point ("1.5 km").
The picture size is read automatically with `ImageGetSize`, so different buffer sizes do not normally need a manual `hud_box`;
the distance bar identified from the navigation's set-up is hidden automatically too. Auto-setup has run on the MINI F54 and BMW F30
(the F30 reported 126×77). On 2026-11-21 the F30 was tested again after removing `hud_box` and `hud_hide` and restarting the head:
the automatically fitted arrow, distance and street displayed normally, with no stray distance bar. Earlier F30 and F25 tests used
manual settings. The files `hud_box`, `hud_hide`, `hud_inst` and
`hud_text_handles` (AGENTS.md) remain overrides for clusters whose set-up or size cannot be read, or for additional surfaces to hide;
`sh carplay-advanced.sh hud-probe` shows what the cluster has.

**HUD effects → HUD picture size** offers **Auto**, **Compact HUD (126 x 77)** and **Large HUD (199 x 129)** for MOST rendering.
Compact fixes the arrow box at 53 x 53; Large keeps the original 100 x 100 box. Auto removes the old manual size overrides and
measures the actual buffer. Existing custom boxes are preserved until a preset is selected and have no preset tick. Apply a change
with **Restart to apply** in a full install; in HUD-only mode reconnect CarPlay. This changes the picture box, not the cluster's
handle layout, factory bar visibility or the Ethernet KOMBI graphics.
The presets apply to 6WA-style picture buffers; genuine 6WB perspective planes keep their own geometry.

Automatic measurement makes up to five non-blocking attempts and accepts usable late replies. A new MOST registration/terminal
identity starts a new series; after an exhausted startup, a new route or return from another renderer permits another bounded
series. Foreign getters do not acquire the HUD or select a cluster layout. Foreign drawing is filtered to rendered terminals; CarPlay preserves the upstream burst/short-warning priority policy and
rechecks it under the send lock before further drawing or clearing. These recovery changes and menu presets have
host regression coverage; their physical acceptance is pending.

A turn-by-turn-only install (`--hud`) starts long after the BMW navigation's set-up, so there the plugin works out the rest itself:

- **6WA or 6WB**: a 6WB is found from its 221 x 158 picture plane (also when the 6WA's picture answers too, as on a BMW F10), from a
  kept set-up whose picture is the 6WB's, or from the navigation drawing on 6WB handles. On a 6WB the directions are also sent to
  the second terminal (82/02), which is the windscreen HUD there, in a box fitted to its size.
- **Where the texts are** (issue #28): a cluster that refuses the street and distance on the usual fields (a BMW F06 with an analog
  cluster and a HUD has them on 0x0c / 0x10 / 0x0d) gets them from the BMW navigation: drive a route with the BMW navigation once
  while CarPlay is connected, and the plugin takes the fields the navigation writes to and keeps them (`hud_texts_seen`).
- **Car and HUD type** in the menu says it instead of guessing: *BMW 6WA cluster* (also an analog cluster with a HUD), *BMW 6WB
  cluster* (no HUD), *BMW 6WB cluster + HUD* (both), *BMW 6WB, HUD only*, *MINI*. The switch files `hud_layout`, `hud_box` and
  `hud_inst` still decide over it.

Street names in other scripts: on a 6WB, a name that Latin-1 cannot hold (Chinese, Cyrillic, Korean) goes in UTF-16, then UTF-8 if
the cluster refuses that, then with the letters it cannot show left out (never "?"); a Korean name a cluster refuses is sent in Latin
letters. When the iPhone gives no road name (some apps, short test drives), the street line shows the maneuver's own description
(`hud_street road`: road names only). While another part of the car draws over the HUD (a speed camera warning), CarPlay waits and
draws its picture again once it is done; a short "no route" from the iPhone (after a reroute) no longer clears the picture.

**On the KOMBI** the street is fitted to the windscreen HUD's width (shortened with USPS abbreviations, `kombi_road_max` /
`kombi_road_ruler`), a highway exit shows its number ("Exit 23B  I-95 N"), the arrow and lanes stay up through short "no route"
gaps, and a maneuver without a distance shows "0 m".

**HUD effects** (MOST, menu *HUD effects*): the maneuver fills up with the effect colour toward the turn and / or blinks near it. The
start marker never fills or blinks.

The pictures as the plugin draws them (white = the way to go, grey = context). They are built by the plugin's own code from
[Mapbox's drawings](https://github.com/mapbox/mapbox-navigation-ios/tree/v0.40.0/MapboxNavigation) (ISC licence, see NOTICE):

![Maneuver pictures](docs/hud-maneuvers.svg)

![Lane strips](docs/hud-lanes.svg)

The BMW navigation always wins: while it guides, the CarPlay directions step aside.

## Supported software

Car-tested configurations:

| Model | HMI build | Verified |
|---|---|---|
| MINI F54, 8.8" | `ID5_1703-490-1650ZD Build 139` | Full-screen CarPlay, iDrive controls, MOST HUD guidance and effects, lanes |
| BMW F30 | `ID5_1803-510-1749I Build 66` | v1.3.0 full install with scanned HMI addresses: full-screen CarPlay, knob tilts, rotation and touchpad; MOST HUD guidance and day/night effects; automatic fitting to a 126×77 buffer, visually verified without `hud_box` / `hud_hide` |

Since 1.5.0 Build 66 is in the built-in table below, with exactly the addresses that scan found.

The menu plugin patches the HMI's code in memory at fixed addresses, so it supports exact software builds, recognised by file
hashes:

| HMI | Build | |
|---|---|---|
| 006_006_006 | ID5_1703-490-1650ZD Build 139 (MINI F54, 8.8") | tested in a car |
| 006_017_006 | ID5_1803-510-1749MA Build 71 | not tried in a car yet |
| NBTevo_ID5_1607_Release | ID5_1607-490-1610T Build 153 (BMW F20) | mapped by a contributor from a car's HMI; full-screen CarPlay on the BMW common layout (the 900 px slot widened to the 1440 design screen, side panel moved off), **tested in a car**; the MINI layout of that build has no CarPlay state to widen |
| NBTevo_ID5_1811_Release | ID5_1811-490-1827D Build 34 (BMW F32) | mapped by a contributor from a car's HMI; HUD directions and knob tilts **tested in a car**, Full-screen CarPlay not tried yet |
| NBTevo_ID5_1803_Release | ID5_1803-510-1749I Build 66 (BMW F30) | the installer's scan of a car's HMI, with which the full install ran in that car (above) |
| NBTevo_ID5_1903_Release | ID5_1903-490-1837J Build 41 (BMW F25, F36) | mapped from a car's HMI (HmiMain3D `027cf939...`); full mode not tried in a car yet. Another HmiMain3D of the same build name exists (`233ac909...`, issue #27): it goes through the scan |
| NBTevo_ID5_1807_Release | ID5_1807-490-1809H Build 29 (BMW F10/F11 retrofit) | mapped from a car's HMI (006_017_006's code moved); full mode not tried in a car yet |

Before it changes anything, the installer reads the head unit's HMI and CarPlay library and compares their hashes with the list
above. On other iDrive 5 software it **searches the HMI for the places the plugin uses** (about 20 s on your computer). If it finds
all of them, it says that this HMI is not supported yet and asks whether to install with the addresses it found (untested on that
build; the plugin still checks every word before it changes it, so a wrong address changes nothing). Either way it prints a link
that opens a GitHub issue with the hashes and the addresses it found: that is all that is needed to add the build to the list. If
the search does not find everything, it stops with nothing changed. The turn-by-turn-only install (`--hud`) patches no HMI code
and does not need a known build. The installer also checks `mm-ipod` (the iPhone driver the directions hook into) by hash in every
mode: an unknown one only gets a note, since the hook works on the iPhone's messages rather than on addresses in it.

> **NBT-AAD.** This plugin has **not been tested together with [NBT-AAD](https://github.com/Sq00ky/Supra-iDrive6-Android-Auto)**
> (Android Auto for the NBT Evo). Both are HMI plugins that use the same cluster channels (the MOST `HUDTerminal`, the KOMBI guidance
> service) and similar hooks, so they may conflict. If you run both, please let me know how it goes:
> [open an issue](https://github.com/st1ng/nbtevo-carplay-advanced/issues/new).

## Prerequisites

- **SSH access on the head unit.** The NBT Evo's SSH server (root login over ENET, `169.254.199.99`) must be enabled; on most units
  it is not by default. The installer does everything over that connection.
- **For the menu: the car coded with A4A** (apps), so the HMI loads app plugins such as this menu. CarPlay itself activated and
  working.
- A **Mac or Linux computer** with `ssh` (OpenSSH), an **ENET cable** (OBD to Ethernet), and the ignition on (the head unit
  running). macOS gives the cable a link-local `169.254.x.x` address by itself; on Linux set that wired connection's IPv4 method
  to "Link-Local Only" (`nmcli connection modify <name> ipv4.method link-local`).

## Install

From this folder (the installer uploads `plugin/` next to it), the installer logs in over SSH, checks the head unit, shows what it
will do and asks before changing anything:

```bash
sh carplay-advanced.sh install
```

It then:

1. checks the plugin files, and that the head unit answers;
2. reads the HMI; for the full plugin on iDrive 5 it identifies the software by hash and searches it for the places the plugin uses
   (an unknown build where the search finds everything asks first; otherwise it stops here, with nothing changed);
3. asks **Proceed?**, copies every file it may replace to `BACKUP/` on your computer *before* it uploads anything, then uploads the
   plugin and backs those files up on the head unit too (copied to `BACKUP/` as well afterwards);
4. installs, prints a summary of what is on the head unit now, and offers to **restart** it.

After the restart: **Media/Radio > CarPlay Advanced Settings**. On a first install all options are off; a reinstall keeps them.

Other commands:

```bash
sh carplay-advanced.sh install --dry-run      # every check and the plan, nothing changed
sh carplay-advanced.sh status                 # what is installed, the links, the backups
sh carplay-advanced.sh uninstall              # back to the original state (--keep-config keeps your switches)
sh carplay-advanced.sh restart                # restart the head unit
sh carplay-advanced.sh check                  # what decides Full-screen CarPlay on this head unit (hashes, the HMI scan, the
                                              # layouts), read only; writes CHECK-<time>.txt and a pre-filled issue link
sh carplay-advanced.sh hud-probe              # HUD shows nothing? asks the cluster and the HUD what they have (~40 s, changes
                                              # nothing; needs "CarPlay directions in HUD" on), then shows five test pictures
                                              # and asks which ones you see; saved in BACKUP/ for an issue
```

Options: `--hud` / `--full` (turn-by-turn only, or everything), `--cluster most|kombi|both` (where the directions go, instead of
what the installer detects), `--yes` (no questions), `--host user@address`, `--help`.

What changes on the head unit: the plugin folder, the settings folder, and **one line** in the boot script (removed again by
uninstall). Everything else happens at run time and is gone after a restart once the plugin is removed.

### Install with NBTApps

The turn-by-turn install is also a package for [NBTApps](https://github.com/tom-pryor/nbtapps), the app store that installs
packages from an Android phone through the NBTApps Agent on the head unit (agent 1.2.0 or later). The package carries the HUD-only
plugin files and this installer; its hooks run `carplay-advanced.sh install --mode hud` (after the files are placed, also for an
update) and `uninstall` (before they are removed) on the head unit, with the same backups as a run from a computer. It is the
`--hud` install only: Full-screen CarPlay, knob tilts and the touchpad on iDrive 5 patch the HMI and need the installer run from a
computer, which finds the software by hash. The package does not detect the generation, so on iDrive 6 the HUD-only menu's touchpad
rows stay off; install from a computer for them.

```bash
python3 tools/nbtapps_pkg.py build --nbtapps ../nbtapps/headunit --key you.key   # out/nbtpkg/<id>-<version>.nbtpkg, signed
python3 tools/nbtapps_pkg.py record --nbtapps ../nbtapps/headunit                # out/nbtpkg/nbtpkg-record.json for a release
```

`--nbtapps` is `headunit/` of a checkout of tom-pryor/nbtapps, whose `tools/nbtpkg.py` builds and signs the archive (it is not kept
here: its licence does not allow redistribution). `nbtapps/listing.json` is the package's listing for
[nbtapps-packages](https://github.com/tom-pryor/nbtapps-packages). Keep the private key out of every repo.

## How it works

The short version. [AGENTS.md](AGENTS.md) has everything: every hook, address, file format and finding from the car.

- **The menu** is an HMI plugin (`libCarPlayMenu.so`), the same kind the HMI uses for its own apps. When the HMI starts, the plugin
  patches the HMI's code in memory (every word is checked first), shadows a few system files with path-manager links (a reboot
  forgets them), and hooks the controller and touchpad input.
- **Full-screen CarPlay** widens the CarPlay slot in the HMI's layout (MINI's own layout, or the common one BMW uses; on
  006_017_006 BMW the HMI's own full-screen layout is switched on) and tells the iPhone the larger screen size.
- **Knob and touchpad** reach CarPlay as real CarPlay input devices: `libcppinch.so`, preloaded into the head unit's Connectivity
  process, adds directions to the knob and turns rotation into a pinch on a hidden touchscreen.
- **Directions**: `librghook.so`, preloaded into the iPod/CarPlay process, decodes the iPhone's iAP2 route guidance. The plugin draws
  it on the MOST `HUDTerminal`, or `librghook-kombi.so` sends it to the Ethernet KOMBI.

## Build and test

```bash
./build.sh                                    # plugin/: the ARMv7 QNX libraries and the menu texts
python3 -m unittest discover -s tests         # the tests (macOS / Linux, needs clang)
python3 tools/hud_previews.py                 # docs/hud-*.svg, after a change to the pictures
```

Building needs only `clang` and `ld.lld`, and no BMW files: the libraries link against empty stand-ins that carry only the names of
the head unit's libraries. `plugin/` is committed prebuilt, so installing needs no build.

The tests run the real code on the computer: the menu's file patches, the HUD pictures, the iAP2 decoder, the KOMBI client against a
fake KOMBI, and the installer against a simulated head unit (its shell, file system and tools).

| Folder | What |
|---|---|
| `src/` | The plugin and its libraries (C / freestanding C++) |
| `plugin/` | The built plugin: what the installer uploads |
| `tests/` | Unit tests |
| `nbtapps/` | The NBTApps package: its two hooks and its listing; `tools/nbtapps_pkg.py` builds it |
| `tools/` | The HUD picture generator (from Mapbox's drawings), the previews, and two scripts for the head unit: `hud_probe.sh` (probes the cluster's HUD) and `hud_sim.sh` (a pretend route, to see the HUD effects without driving) |
| `docs/` | The HUD previews |
| `.claude/skills/` | Skills for AI coding agents (below) |

### Skills for AI agents

Much of this project was built with an AI coding agent ([Claude Code](https://claude.com/claude-code)). `AGENTS.md` is written for
such agents as much as for people, and `.claude/skills/` holds two task guides that an agent loads when the task comes up:

- **`hmi-menu`**: adding, moving or removing menu rows. The menu lives in three files that must agree (the XML, the texts and the
  handlers); its `check_menu.py` checks that they do.
- **`hud-glyphs`**: the HUD pictures: regenerating them from Mapbox's drawings, changing the procedural ones (roundabouts, lanes,
  digits), the piece budget, and `preview.py`, which renders any picture to SVG exactly as the head unit builds it.

## Credits

- **[NBT-AAD](https://github.com/Sq00ky/Supra-iDrive6-Android-Auto)** by nanaisu: Android Auto for the NBT Evo. This project stands on
  their reverse engineering: the HMI plugin interface, the MOST/DSI client and the HUD terminal layout, and the Ethernet KOMBI
  route-guidance stack, which `src/kombi.h` ports (with their captured route graph, `src/kombitemplate.h`, unchanged). Thank you.
- **[NBT-AAD USB Tools](https://github.com/Yalozo/nbt-aad-usb-tools)** by Yalozo: the installer's pre-installation checks follow
  theirs.
- **[Mapbox Navigation SDK for iOS](https://github.com/mapbox/mapbox-navigation-ios)** v0.40.0: the maneuver and lane drawings
  (ISC licence), turned into HUD polygons by `tools/hud_glyphs.py`.
- [ftojke/BMW-iDrive6-CarPlay-HUD](https://github.com/ftojke/BMW-iDrive6-CarPlay-HUD),
  [JayJay3071/nbt-android-auto](https://github.com/JayJay3071/nbt-android-auto),
  [luka-dev/mib2q-carplay-rgi](https://github.com/luka-dev/mib2q-carplay-rgi) and [f-io/LIVI](https://github.com/f-io/LIVI):
  findings and formats that helped (AGENTS.md, References).
- **Contributors**: [ghackt](https://github.com/ghackt) (the 1.2.x fixes, ported into 1.3.0, and 1.3.1-1.4.6, ported into 1.5.0:
  the iAP2 link fixes, the 6WB detection and windscreen-HUD copies, Car and HUD type, Restart CarPlay, the text encodings, the street
  fallback, the 1903 and 1807 builds, the `check` action and much more), [FreZZZeR](https://github.com/FreZZZeR) (`hud_box` /
  `hud_hide`, PR #13; the F30 Build 66 scan and its docs, PR #20), [Barlows](https://github.com/Barlows) (Full-screen CarPlay on 1607,
  PR #18), [michalkulesza](https://github.com/michalkulesza) (the 1811 build, PR #16), tangshijiao (the 6WB in Chinese: UTF-16
  texts, the menu in Chinese, the 6WB from the set-up), drk9106 (the F06's text fields and the iDrive 6 touchpad, issues #28 / #29),
  nedelcovicileo-gif (the F10 6WB, issue #25), and the owners who tested in their cars and sent logs, handle maps and files:
  cfrogjump (F25), mrmilankd (F31), judirado-byte and jdog-35 (F32), Barlows (F20), itstheodor (F36), Sir-Gordon (F06), orionroad,
  F31-6MT, Zhilongluo, jskmsn-sketch, ONSS12.

## Feedback

Tried it on another car or another software build, found a bug, or run it next to NBT-AAD? Please
[open an issue](https://github.com/st1ng/nbtevo-carplay-advanced/issues/new).

## License

[PolyForm Noncommercial 1.0.0](LICENSE), the installer included: free for personal, hobby, research and educational use, not for
commercial use. The exceptions are Mapbox's drawings (`src/hudglyphs.h` and the previews in `docs/`, ISC) and the files from NBT-AAD
(PolyForm Noncommercial, with their notice). Details in [NOTICE](NOTICE).

Not affiliated with BMW, MINI, Apple or Harman. BMW, MINI, iDrive and CarPlay are trademarks of their owners. For educational
purposes only, on your own car and at your own risk (see the disclaimer at the top): it changes how your head unit runs, though
everything it changes can be undone with `uninstall`.
