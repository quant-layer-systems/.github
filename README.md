# .github

Organisation profile for Quant Layer Systems. GitHub shows `profile/README.md` on the organisation page.

## Regenerating the profile GIFs

The animated banners in `profile/media/*.gif` are rendered from the matching `*.svg` files. After editing an SVG, regenerate its GIF:

```sh
python3 scripts/render_profile_gif.py            # all GIFs
python3 scripts/render_profile_gif.py hero footer  # selected GIFs
```

Requires Google Chrome, ffmpeg and Pillow. Set `CHROME` to point at a different browser binary.
