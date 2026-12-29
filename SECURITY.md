# Security

Use only trusted boards and a dedicated local account. The server has no user authentication. Keep it bound to 127.0.0.1. Never proxy it to a public network. Clearing site data removes the recovery copy. Downloaded files and local tool logs can remain on disk. Inspect CAD references, macros and CSV fields before opening generated files in other tools.

The application accepts JSON under a 6 MB request cap. Use boards under 5 MB. Workers use temporary directories, fixed file names, whitelisted operations, argument lists without a shell, two execution slots and a 120 second deadline. Linux worker limits include 100 CPU seconds soft per process, 64 MB per file and 6 GiB data space. Freerouting has a 1 GiB heap and setup disables analytics. Its Linux launcher denies connection and message syscalls using libseccomp. No application design upload or archive extraction endpoint exists.

The limits do not confine native CAD parsers or provide a hostile-file sandbox. External references, embedded data, resource exhaustion and local processes remain risks. Never run as administrator. Use a disposable offline VM when reviewing third-party files. Report vulnerabilities privately using GitHub private reporting if available, otherwise request a private channel from the maintainer. Exclude designs and exploit details from public tickets.

## Native preview

Use a private install folder without other writers. The WebView2 profile, SQLite catalogue and bundled executable tree are trusted. Only origin-checked messages from the application page are processed. The worker is invoked directly with a restricted executable search path. Desktop jobs are time limited but do not have Linux seccomp or the Linux memory limits. Freerouting is invoked with disabled analytics and telemetry flags. The desktop does not enforce system-wide network isolation. For sensitive jobs use a disconnected machine. Windows WebView2 maintenance is controlled by Microsoft and device policy.

The simulator accepts a finite numeric excitation, enumerated analyses and supported passive values. Node names are mapped to internal tokens. User SPICE commands, paths, model includes and raw netlists are not accepted. Never replace the native runtime with untrusted binaries. The preview is unsigned.

The Windows release check is optional. With confirmation the host makes an HTTPS GET to the fixed repository latest-release endpoint, without redirects or cookies. GitHub receives normal request metadata such as the IP address. No release content is executed. Treat all release text and hashes as unauthenticated until verified through a separate trusted channel. Use only trusted schematic and project files. The import filter is a compatibility check and offers no sandbox.
