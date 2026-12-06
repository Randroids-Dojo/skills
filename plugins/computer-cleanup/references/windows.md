# Windows execution notes

- Discover actual home/known folders, volumes and active processes. OneDrive redirection, SDK and package-store locations vary. Do not hydrate cloud-only content just to inventory it.
- Compare free bytes on the same volume. Logical totals may overstate recovery because of hard links, compression, sparse files and concurrent builds.
- Prefer supported cache-manager operations and current local help. Preserve in-use checks. A documented cache-clean flag is not the same as forcing past a denied action; never use flags or another route to bypass an approval/safety rejection.
- Keep current runtimes, SDKs, emulator originals, app databases, credentials and signing material. Temporary simulator disks, final release artifacts, caches and user saves are different categories.
- Use one shell/API end-to-end for destructive filesystem work. Validate exact resolved absolute targets and reparse points, and use literal paths. Do not enumerate in PowerShell and build a `cmd /c` deletion string from the results.
- Long paths can interrupt traversal/removal halfway. Use compatible extended-length/native APIs and recheck actual absence. Do not ignore unreadable entries after a failed preflight.
- Millions of small files may take much longer to delete than byte size suggests. Prefer a bounded worker pool with records over many independent shells. Faster native read-only-file handling must keep the same target, permission and error checks. Do not change ACLs or disable protection for speed.
- Preserve app saves/settings/custom content before supported uninstallers. A prior shortlist is not permission to remove every other installed app. If login/admin access blocks a flow, finish other work and report the blocker. A local fallback requires verified installation payload/custom-data/install-record knowledge; deleting a folder does not prove a complete uninstall.
- Preserve recovery data and unique personal files; do not empty the Recycle Bin indiscriminately. Use authorized access and credential storage. Do not search for vault unlock passwords or bypass rejected operations.
