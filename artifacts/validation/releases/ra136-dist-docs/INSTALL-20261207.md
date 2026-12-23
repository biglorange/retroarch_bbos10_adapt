# Install / acceptance — 2026-12-07 RC

## Artifact

```text
dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar
sha256 73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3
```

The BAR is unsigned and keeps `Application-Development-Mode: false` so it can
overwrite the installed release app. A development-mode repack triggers
`550 ApplicationModeMismatchError`.
Sideload with BB10 development mode enabled, or re-sign with your own keys.

## Before install

Back up at least:

```text
/accounts/1000/shared/misc/retroarch/retroarch.cfg
/accounts/1000/shared/misc/retroarch/retroarch-core-options.cfg
/accounts/1000/shared/misc/retroarch/saves/
/accounts/1000/shared/misc/retroarch/states/
/accounts/1000/shared/misc/retroarch/system/
```

A clean uninstall may remove app-private data under
`/accounts/1000/appdata/com.RetroArch.../`; the shared config/saves are
separate, but back them up anyway.

## Install

The BB10 deploy service uses TLSv1/TLS_RSA. Java 17/27 reject it, so use Java 8
and the security override in `scripts/java8-legacy.security`.

Helper (host side, requires `Q10_PASSWORD`):

```sh
Q10_PASSWORD='<device-password>' \
  ra136-adapt/scripts/install-bar-136.sh 192.168.123.108
```

Equivalent manual command:

```sh
BB=bb10-nanocoat/toolchain/bbndk/host_10_3_1_12/linux/x86
export PATH=/usr/lib/jvm/java-8-openjdk/jre/bin:$PATH
export JAVA_TOOL_OPTIONS="-Djava.security.properties=$PWD/ra136-adapt/scripts/java8-legacy.security -Djdk.tls.client.protocols=TLSv1 -Dhttps.protocols=TLSv1"
"$BB/usr/bin/blackberry-deploy" -installApp \
  -device 192.168.123.108 \
  -password '<device-password>' \
  -package "$PWD/ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar"
```

Do not run `blackberry-deploy` on the Q10; it is a host-side BBNDK Java tool.

## After install

Run the post-install config/permission deploy:

```sh
ra136-adapt/scripts/deploy-136.sh --apply
```

This merges the real config, installs per-core configs, fixes
`save/*` and `system/vmrp` ownership/permissions, enables nano letterbox,
and sets `G`/`B` hotkeys. Connection order is auto-probed:
USB → LAN → Tailscale.

Important: on this BB10 build `GET_SAVE_DIRECTORY` is empty. VMRP uses
`system/vmrp` as its runtime and actual save directory, not `saves/vmrp`.
The deploy step must fix its GID/permissions after every clean install.

## Acceptance checklist

- First launch reaches the RetroArch UI.
- Chinese UI has no missing-glyph boxes.
- nano/J2ME JAR loads and letterbox is 540×720 with side bars.
- VMRP MRP loads; E does nothing; Y right soft key; Q left soft key.
- Java Space attacks; B slow motion; G fast-forward may be unsupported
  in Java (known).
- MRP save/load and Java RMS save/load work after a cold start.
- Audio works; switching VMRP↔nano works.
- MRP exit leaves black screen; left Shift → Close Content works.
- No input_probe, rms-diag, vmrp_audio.log, or new core dump appears.
- Save directories and files remain writable by the app.

## Known issues

See `RELEASE-NOTES-20261207.md` and
`ra136-adapt/KNOWN-ISSUES.md`.
