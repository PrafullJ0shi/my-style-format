# youtube

Helper for the video step. `youtube.py` prints the title and description for the proof video
from the config, and a short upload checklist. It does not upload anything: you upload from your
own account, so the video is yours.

```
python youtube/youtube.py examples/pss-bca-s114/config.yaml
```

Settings that matter: Public, "not made for kids", 1080p. After the upload, set `video.url` and
`video.caption` in the config and build again, and the proof page gets the link and its QR code.
