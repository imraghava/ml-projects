#!/usr/bin/env bash
# Downloads the public-domain books (Project Gutenberg texts as packaged in the NLTK data "gutenberg" corpus, from
# GitHub), checks the archive's SHA-256, and unpacks the 10 books Story Spinner uses into data/gutenberg/.
set -euo pipefail
cd "$(dirname "$0")/.."
URL=https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/gutenberg.zip
SHA=2d3c3ab548c653944310f37f536443ec85d0a0ad855fcae217a0c9efdce2d611
BOOKS="bryant-stories burgess-busterbrown carroll-alice austen-emma austen-persuasion austen-sense chesterton-ball chesterton-brown chesterton-thursday melville-moby_dick"
if [ -f data/gutenberg/melville-moby_dick.txt ]; then echo "data/gutenberg is already there"; exit 0; fi
mkdir -p data
tmp=$(mktemp -d)
curl -sSfL -o "$tmp/gutenberg.zip" "$URL"
echo "$SHA  $tmp/gutenberg.zip" | sha256sum -c --quiet
mkdir -p data/gutenberg
for b in $BOOKS; do unzip -q -o -j "$tmp/gutenberg.zip" "gutenberg/$b.txt" -d data/gutenberg; done
unzip -q -o -j "$tmp/gutenberg.zip" "gutenberg/README" -d data/gutenberg
rm -rf "$tmp"
ls data/gutenberg
