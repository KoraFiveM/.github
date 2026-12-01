#!/usr/bin/env bash
# Usage: package_release.sh <tag> <resource-name>
# Zips the checked-out resource (without dev files) and uploads it to the GitHub Release for <tag>,
# creating the release (notes from .workspace/CHANGELOG.md, else a root CHANGELOG.md, else generated) if needed.
set -euo pipefail

tag="$1"
name="$2"
zip_file="${name}-${tag}.zip"

git archive --format=zip --prefix="${name}/" -o "${zip_file}" HEAD -- . \
    ':(exclude).github' ':(exclude).workspace' ':(exclude)test' ':(exclude)tests' ':(exclude)tools' \
    ':(exclude).kora-ci'

if gh release view "${tag}" >/dev/null 2>&1; then
    gh release upload "${tag}" "${zip_file}" --clobber
elif [ -f .workspace/CHANGELOG.md ]; then
    gh release create "${tag}" "${zip_file}" --title "${tag}" --notes-file .workspace/CHANGELOG.md
elif [ -f CHANGELOG.md ]; then
    gh release create "${tag}" "${zip_file}" --title "${tag}" --notes-file CHANGELOG.md
else
    gh release create "${tag}" "${zip_file}" --title "${tag}" --generate-notes
fi
