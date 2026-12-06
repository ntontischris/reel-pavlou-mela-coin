#!/usr/bin/env bash
# Last progress line of the background render, and what is in /content/out.
tr '\r' '\n' < /content/render.log | grep -aE "Capturing frame|Encoding|Render complete|rendered in|✗|rror" | tail -2
ls -la /content/out 2>/dev/null | tail -3
