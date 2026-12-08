# Hourly update

data.js is written by a scheduled task on Pieter's Claude account ("Noda office TV hourly data update"), weekdays at 12 minutes past each hour, 07:12 to 17:12.
It reads the Admin page database, the ClickUp sprint page (read-only: sprint counts and future leave) and writes data.js here only when something changed.
Edit things on the Admin page, not in this repository. To push a change by hand: Admin > "Copy data.js text", paste into data.js, commit.
Files: index.html (the TV page), common.js, data.js (all content), widget.html (small card for Pieter's app).
