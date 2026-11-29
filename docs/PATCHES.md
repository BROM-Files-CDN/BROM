# Patch system

Patches are stored as **plain folders** (no `.zst`, no whole-file blobs where a
member-level patch is possible).

```
patches/
├── tree/                 # files copied over the composed port tree, editable
├── tree_deletions.txt    # paths removed from the port tree
├── zip/                  # per-archive member patches
│   └── system/system/priv-app/SecSettings/SecSettings.apk/
│       ├── members/classes2.dex      # only the changed zip member
│       ├── delete.txt                # optional member deletions
│       └── sign                        # re-sign this apk after patching
└── keystore              # signing key (android/android, alias ps)
```

## How apply works

`tools/apply_patches.py <port-tree>`:

1. rsync `patches/tree/` over the port tree
2. apply `tree_deletions.txt`
3. for each `patches/zip/<archive>/`: rewrite the archive from the base image,
   replacing only `members/*` and deleting `delete.txt` entries, then
   `zipalign -p 4` + `apksigner sign` when the `sign` marker exists.

## The signature rule (important)

An APK's signature covers **all** members. Replacing `classes2.dex` invalidates
the signature, so the APK must be re-signed.

Android enforces that every app sharing a `sharedUserId` (e.g.
`android.uid.system`) has the **same signer**. Re-signing a single app with our
key therefore fails with:

```
IllegalStateException: Signature mismatch on system package ... for shared user
```

Two valid modes:

1. **Tree mode (default, current builds)** – whole files are replaced; their
   original Samsung signatures are intact, so shared UIDs stay consistent.
2. **Full re-sign mode (UN1CA-style)** – re-sign **every** APK with our platform
   key so all shared users are consistent, and patch the framework checks that
   still expect Samsung's keys. This is what enables member-level patching of
   system apps such as SecSettings.

Do not mix the two: a patched + re-signed system app inside an otherwise
Samsung-signed ROM will not boot.

## Adding an app patch (member mode)

```bash
# 1. unpack the stock APK from the composed baseline tree
mkdir -p patches/zip/system/system/priv-app/SecSettings/SecSettings.apk/members
cp path/to/patched/classes2.dex \
   patches/zip/system/system/priv-app/SecSettings/SecSettings.apk/members/
touch patches/zip/system/system/priv-app/SecSettings/SecSettings.apk/sign

# 2. build (requires full re-sign mode)
python3 build.py --zip
```

## Converting existing whole-file patches

```bash
python3 tools/make_zip_patches.py --baseline /path/to/unpatched/composed/tree
```

This walks `patches/tree`, compares each APK/JAR against the baseline, stores
only changed/new members, records deletions, and removes the whole archive from
`patches/tree`.

The baseline must be the **same firmware base** the patched file came from
(otherwise every member differs and the "patch" becomes a full replacement).

## Current status

- `patches/tree/` – extracted and editable (9,190 files)
- engine + generator – implemented (`tools/apply_patches.py`,
  `tools/make_zip_patches.py`)
- member patches – require full re-sign mode, not enabled yet
