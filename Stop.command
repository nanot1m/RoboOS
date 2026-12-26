#!/bin/zsh
launchctl remove local.roboos.vision

launchctl bootout "gui/$(id -u)/local.roboos.alias" 2>/dev/null || true
