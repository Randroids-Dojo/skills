# macOS execution notes

- Discover home, volumes, actual backup mounts and running apps/builds. Do not hardcode `/Users/...`, an Apple account, a development layout or an external drive name.
- APFS volumes share containers. Measure actual available/free bytes consistently on the identified volume; purgeable space and overlapping folder totals are not recovered bytes. Clones, hard links and sparse files complicate logical totals.
- Use supported cache managers and current local help. Preserve active package environments, app support/data, SDKs, current Xcode/Unity tools and agent dependencies. DerivedData/build caches differ from Xcode Archives, dSYMs and signed release evidence. Do not erase all simulators or runtime images routinely.
- iCloud Drive and `~/Library/CloudStorage` placeholders are not local backups. Use supported local eviction where appropriate, not deletion that propagates to the cloud. Verify server-side destination identity and upload completion before removing unique source.
- Choose metadata-preserving archive tools/formats, such as appropriate native `ditto`/`tar` options after checking current help. Preserve needed links, resource forks, extended attributes and executable bits without following links into unrelated folders. Test restoration on an appropriate filesystem.
- Do not routinely delete Time Machine backups/local snapshots. Preserve System/Data roots, Keychains, vaults, signing/provisioning material and other users' data. Do not export signing keys into ordinary archives.
- Prefer supported uninstallers for apps with services/system extensions. Removing a bundle does not prove component removal. Preserve saves, libraries, custom content and license information.
- Before recursive work, validate the resolved exact target, unexpected links and volume boundaries. Confirm that an expected external/cloud mount is actually mounted, not an ordinary directory at its old mount path.
- Use the environment's supported secure mechanism if elevation is necessary. Do not put passwords in scripts/config, disable SIP/protection or bypass denied operations. Complete other safe targets while an item is blocked.
