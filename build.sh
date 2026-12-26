#!/bin/zsh
set -e
cd "${0:A:h}"
name="$(/usr/sbin/scutil --get LocalHostName 2>/dev/null || true)"
if [[ "$name" =~ ^[a-zA-Z0-9-]+$ ]]; then
  printf '#define ROBO_MAC_HOST "%s"\n' "$name" > firmware/RoboOS/MacName.h
else
  rm -f firmware/RoboOS/MacName.h
fi
"/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli" compile -j 6 --fqbn m5stack:esp32:m5stack_cores3:CDCOnBoot=cdc,PartitionScheme=app3M_fat9M_16MB --output-dir work/buildout firmware/RoboOS
