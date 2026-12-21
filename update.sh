#!/bin/bash
set -e
cd /home/steve/sewanee-rss
source venv/bin/activate
python generate_feed.py
python generate_georgia.py
python generate_kenyon.py
python generate_wip.py

if [ -n "$(git status --porcelain *.xml)" ]; then
  git add sewanee.xml georgia.xml kenyon.xml wip.xml
  git commit -m "Update feeds $(date +'%Y-%m-%d')"
  git push origin main
fi
