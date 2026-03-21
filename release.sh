#!/usr/bin/env bash
echo "--> Updating version to $1"
echo "__version__ = '$1'" > src/pytfi/version.py

echo "--> Building wheel version $1"
pixi run release

if [ $? -ne 0 ]; then 
  echo "The command failed with exit status $?" 
  exit 1 
fi

echo "--> Pushing commit and generating github release v$1"
jj commit -m "Update release to $1"
jj bookmark move main --to @-
jj git push
if [ $? -ne 0 ]; then 
  echo "The command failed with exit status $?" 
  exit 1 
fi

echo "--> Generating github release v$1"
gh release create v$1 --generate-notes
if [ $? -ne 0 ]; then 
  echo "The command failed with exit status $?" 
  exit 1 
fi
