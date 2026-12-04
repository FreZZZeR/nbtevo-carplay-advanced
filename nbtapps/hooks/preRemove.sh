#!/bin/ksh
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# NBTApps hook, runs on the head unit as root before the package's files go: takes the plugin off with the installer's own
# uninstall (the boot-hook line, the links, the plugin folder, the switches), after a backup in /var/opt/carplay-advanced-backups.
# A failure here is logged by the agent and the removal goes on.
set -eu
APP=${NBT_APP_DIR:?}
exec /bin/sh "$APP/carplay-advanced.sh" uninstall --yes
