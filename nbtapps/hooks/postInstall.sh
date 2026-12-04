#!/bin/ksh
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# NBTApps hook, runs on the head unit as root after the package's files are in ${app}: installs the plugin with the
# CarPlay Advanced Settings installer that came in the package (carplay-advanced.sh), the same code and the same backups as
# a run from a computer. Also an update: install keeps the switches.
#
# It is the turn-by-turn install (--mode hud): no HMI patch, no hash of HmiMain3D (the head unit has no hash tool; the full
# install, with its HMI patches, needs a computer to find the software, see README). The generation is not detected here
# (--kind id5, the safe side): on iDrive 6 the HUD-only menu's touchpad rows stay off; install from a computer to get them.
set -eu
APP=${NBT_APP_DIR:?}
exec /bin/sh "$APP/carplay-advanced.sh" install --payload "$APP/plugin" --mode hud --kind id5 --yes
