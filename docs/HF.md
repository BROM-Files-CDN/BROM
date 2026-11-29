# Hosting BROM updates on Hugging Face

The release ZIPs live in a **public dataset repo**:
<https://huggingface.co/datasets/qoij/brom-ota>

Download URL shape (public, no token, CDN, supports HTTP Range):

```
https://huggingface.co/datasets/<user>/<repo>/resolve/main/<file>?download=true
```

## Setup (once)

1. Create a dataset repo on huggingface.co (public, no gating) — done:
   `qoij/brom-ota`
2. Create a **Write** token: <https://huggingface.co/settings/tokens>
   (fine-grained tokens can be scoped to the one repo)
3. `ota/hf.json`:

```json
{
  "repo": "qoij/brom-ota",
  "repo_type": "dataset"
}
```

`huggingface_hub` is installed in `bin/hf-venv` (separate from the build venv).

## Upload + publish

```bash
cd /home/qoij/BROM
bin/hf-venv/bin/python tools/upload_hf.py --version 1.6 --publish
# or
HF_TOKEN=hf_xxx bin/hf-venv/bin/python tools/upload_hf.py --version 1.6 --publish
```

It creates the repo if needed, uploads through `huggingface_hub` (LFS/Xet,
chunked + resumable, progress bars), then `HEAD`s each public URL and checks
`Content-Length`. `publish.py` computes `size` + `sha256` locally for any
non-pixeldrain URL and writes `ota/latest.json`.

Hugging Face also exposes `X-Linked-ETag`, which equals the SHA-256 of the
file — handy for spot checks:

```bash
curl -sI "https://huggingface.co/datasets/qoij/brom-ota/resolve/main/BROM_v1.6_a04.zip?download=true" \
  | grep -i x-linked-etag
```

## Notes

- Public dataset repos have no egress bill and no hotlink flagging.
- Keep one release per device to stay tidy; old files can be deleted from the
  repo web UI (History → delete file) or with `huggingface_hub.delete_file`.
- Private repos would break the updater (it downloads without credentials).
- The APK needs no change: it follows whatever URL `latest.json` carries, and
  `DownloadManager` handles Hugging Face's 302 redirect to the CDN.
