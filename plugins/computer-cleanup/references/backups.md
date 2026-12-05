# Backup and restoration gates

Use this for unique/potentially useful files, app state and project evidence. Reproducible caches do not require an archive, but confirm their producer and retained inputs.

- Inventory unpublished, untracked and ignored work, originals, saves/settings, and useful release/test evidence. A Git bundle alone excludes working-copy changes, untracked files and LFS payloads.
- Keep credentials and signing identities in existing authorized secure storage. Do not export/upload them in ordinary archives. Retain local material whose necessary backup would exceed the user's permission/privacy boundaries.
- Verify the actual connected account, destination and appropriate privacy. Do not invent IDs, reuse someone else's account, or make backups public to get a download link.
- Check staging and restore-test capacity before archiving. Prefer existing verified project storage or bounded/streaming transfers when disk space is scarce. Do not fill the system disk with an archive plus duplicate parts; pause safely if capacity is insufficient.
- Record original paths, archive-relative paths, byte counts, checksums and restoration instructions. Preserve necessary symlink, executable-bit, resource-fork and extended-attribute metadata with an appropriate format. Do not silently dereference links or omit unique files to shrink the archive.

Before deletion:

1. Settle writers where authorized or use a consistent snapshot. Finish and integrity-test the archive, verify source coverage, and recheck source changes before deleting it.
2. Upload to the intended destination. Queued uploads, local synced copies, listings and size-only checks are insufficient.
3. Read/download remote bytes through that account/destination and verify size and SHA256. Verify the uploaded manifest and restore instructions too. Keep signed URLs and tokens out of logs, scripts and reports.
4. Restore representative important material into a new isolated directory and verify contents, relevant metadata and usability. Git needs native object/checkout checks; app saves need an original-path/reinstall mapping. Do not overwrite live source or app profiles for a test.
5. Keep changed, uncovered or unverifiable source. Record successful checks and exact deletion targets. Remove only task-owned staging/test copies with no new unique work after verification.

The [backup helper](../scripts/backup.py) records artifact hashes, splits a closed archive into provider-sized parts, verifies downloaded files and reconstructed archive hashes, and assembles into a new file. It does not upload, delete source, inspect archive coverage, or extract files. Success proves bytes, not destination identity, privacy, source completeness, or a useful restoration.

```text
python scripts/backup.py record ARCHIVE --output MANIFEST
python scripts/backup.py split ARCHIVE --output-dir NEW_PARTS_DIRECTORY --part-mib 64
python scripts/backup.py verify MANIFEST --directory REMOTE_DOWNLOAD_DIRECTORY
python scripts/backup.py assemble MANIFEST --directory REMOTE_DOWNLOAD_DIRECTORY --output NEW_ARCHIVE
```

Choose part size from the current provider/tool's verified limit, not this example. Upload every part plus the manifest and use the recorded order. Verify every remote part **and** the combined archive hash. Do not keep a large original plus all local parts indefinitely afterward.

Keep receipts outside public source trees. Distinguish material verified in a project remote, verified in cloud/external storage, and retained locally. A deduplicated local recovery copy preserves data but is not an off-device backup.
