#!/bin/bash
set -e
cd /home/steve/sewanee-rss
source venv/bin/activate
python generate_feed.py
python generate_georgia.py
python generate_kenyon.py
python generate_wip.py
python generate_sun.py
python generate_glr.py
python generate_democracy.py
python generate_reveal.py
python generate_longreads.py
python generate_branswell.py

if [ -n "$(git status --porcelain *.xml)" ]; then
  git add sewanee.xml georgia.xml kenyon.xml wip.xml sun.xml glr.xml democracy.xml reveal.xml longreads.xml branswell.xml
  git commit -m "Update feeds $(date +'%Y-%m-%d')"
  git push origin main
fi
