#!/bin/zsh
set -e
cd "${0:A:h}"
work/env/bin/python core/setup_wifi.py
